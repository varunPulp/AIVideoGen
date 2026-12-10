"""Render a simple local storyboard video with FFmpeg."""

from datetime import datetime
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from script_generator import VideoScript


OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output_videos"


def _format_srt_time(seconds: int) -> str:
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},000"


def write_subtitles(script: VideoScript, output_path: Path) -> None:
    """Write scene narration timings in standard SRT format."""
    current_time = 0
    entries: list[str] = []
    for number, scene in enumerate(script.scenes, start=1):
        end_time = current_time + max(1, int(scene.duration_seconds))
        entries.append(
            f"{number}\n"
            f"{_format_srt_time(current_time)} --> {_format_srt_time(end_time)}\n"
            f"{scene.narration}\n"
        )
        current_time = end_time
    output_path.write_text("\n".join(entries), encoding="utf-8")


def _create_local_voice(text: str, output_path: Path) -> bool:
    """Use Windows' native SAPI engine to create a local WAV file."""
    safe_text = text.replace("\"", "\"\"").replace("\r", " ").replace("\n", " ")
    safe_output = str(output_path).replace("\\", "\\\\").replace("\"", "\"\"")
    script_path = output_path.with_suffix(".vbs")
    script_path.write_text(
        f'''Set voice = CreateObject("SAPI.SpVoice")
Set stream = CreateObject("SAPI.SpFileStream")
stream.Format.Type = 22
stream.Open "{safe_output}", 3, False
Set voice.AudioOutputStream = stream
voice.Speak "{safe_text}"
stream.Close
''',
        encoding="utf-8",
    )
    result = subprocess.run(
        ["cscript.exe", "//nologo", str(script_path)],
        capture_output=True,
        text=True,
    )
    script_path.unlink(missing_ok=True)
    return result.returncode == 0 and output_path.exists()


def _safe_text(value: str, max_length: int = 100) -> str:
    """Keep text readable and safe for FFmpeg's drawtext filter."""
    value = re.sub(r"[^A-Za-z0-9 .,!?-]", "", value)
    return value[:max_length].strip()


def render_storyboard(script: VideoScript) -> Path:
    """Create a basic 1280x720 MP4 from the script's scenes."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = OUTPUT_DIR / f"{timestamp}_storyboard.mp4"
    subtitles_path = OUTPUT_DIR / f"{timestamp}_subtitles.srt"
    write_subtitles(script, subtitles_path)

    colors = ["#172554", "#164e63", "#14532d", "#581c87"]
    filters: list[str] = []
    command: list[str] = ["ffmpeg", "-y"]
    with tempfile.TemporaryDirectory(prefix="aivideogen_") as temp_dir:
        temp_dir_path = Path(temp_dir)
        silent_path = temp_dir_path / "silent.mp4"

        for index, scene in enumerate(script.scenes):
            duration = max(1, int(scene.duration_seconds))
            command.extend([
                "-f", "lavfi",
                "-i", f"color=c={colors[index % len(colors)]}:s=1280x720:r=30:d={duration}",
            ])
            scene_text = _safe_text(f"Scene {scene.number}: {scene.narration}")
            escaped = scene_text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\\\'")
            filters.append(
                f"[{index}:v]drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':"
                f"text='{escaped}':fontcolor=white:fontsize=42:x=70:y=300:"
                "box=1:boxcolor=black@0.45:boxborderw=24"
                f"[v{index}]"
            )

        joined = "".join(f"[v{index}]" for index in range(len(script.scenes)))
        subtitle_file = str(subtitles_path).replace("\\", "/").replace(":", "\\:")
        filters.append(
            f"{joined}concat=n={len(script.scenes)}:v=1:a=0[base];"
            f"[base]subtitles='{subtitle_file}':"
            "force_style='FontName=Arial,FontSize=18,PrimaryColour=&H00FFFFFF,"
            "BackColour=&H80000000,Alignment=2'[outv]"
        )
        filter_graph = ";".join(filters)

        command.extend([
            "-filter_complex", filter_graph,
            "-map", "[outv]",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            str(silent_path),
        ])
        subprocess.run(command, check=True, capture_output=True, text=True)

        voice_files: list[Path] = []
        for index, scene in enumerate(script.scenes, start=1):
            voice_path = temp_dir_path / f"voice_{index}.wav"
            if not _create_local_voice(scene.narration, voice_path):
                shutil.copyfile(silent_path, output_path)
                return output_path
            voice_files.append(voice_path)

        concat_list = temp_dir_path / "audio.txt"
        concat_list.write_text(
            "\n".join(f"file '{path.as_posix()}'" for path in voice_files),
            encoding="utf-8",
        )
        narration_path = temp_dir_path / "narration.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c:a", "pcm_s16le", str(narration_path)],
            check=True,
            capture_output=True,
            text=True,
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(silent_path), "-i", str(narration_path), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", str(output_path)],
            check=True,
            capture_output=True,
            text=True,
        )
    return output_path
