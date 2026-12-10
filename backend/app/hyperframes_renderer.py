"""Render approved storyboards through the local HyperFrames CLI."""

from dataclasses import asdict
import json
from pathlib import Path
import shutil
import subprocess

from script_generator import VideoScript


PROJECT_ROOT = Path(__file__).resolve().parents[2]
HYPERFRAMES_ROOT = PROJECT_ROOT / "hyperframes_projects"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output_videos"


HTML_TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1920, height=1080" />
  <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
  <style>
    :root { --ground:#08131f; --ink:#f4fbf7; --muted:#a8bbb3; --accent:#65e6aa; --card:#122738; }
    * { box-sizing:border-box; margin:0; padding:0; }
    html, body { width:1920px; height:1080px; overflow:hidden; background:var(--ground); }
    #root { position:relative; width:100%; height:100%; overflow:hidden; color:var(--ink); font-family:Inter,Arial,sans-serif; background:radial-gradient(circle at 80% 12%,#18543e 0,transparent 35%),var(--ground); }
    .grid { position:absolute; inset:0; opacity:.17; background-image:linear-gradient(#b6f4d51c 1px,transparent 1px),linear-gradient(90deg,#b6f4d51c 1px,transparent 1px); background-size:72px 72px; transform:perspective(900px) rotateX(58deg) scale(1.5); transform-origin:center bottom; }
    .orb { position:absolute; width:620px; height:620px; right:-170px; top:-260px; border-radius:50%; background:radial-gradient(circle,#65e6aa66 0,transparent 68%); filter:blur(10px); }
    .topline { position:absolute; z-index:6; left:100px; top:75px; color:var(--accent); font-size:18px; letter-spacing:6px; font-weight:700; }
    .hero { position:absolute; z-index:3; left:100px; top:155px; width:1120px; }
    .hero h1 { font-size:90px; line-height:1.02; letter-spacing:-4px; font-weight:900; }
    .hero p { color:var(--muted); font-size:30px; line-height:1.25; margin-top:34px; max-width:880px; }
    .badge { position:absolute; z-index:6; right:110px; bottom:110px; border:1px solid #65e6aa77; border-radius:99px; padding:14px 22px; color:var(--accent); letter-spacing:2px; font-size:16px; }
    .progress { position:absolute; z-index:6; left:100px; right:100px; bottom:62px; height:4px; background:#1b3548; transform-origin:left; }
    .progress i { display:block; height:100%; width:100%; background:var(--accent); transform-origin:left; transform:scaleX(0); }
    .scene { position:absolute; left:100px; right:100px; top:110px; bottom:110px; display:flex; flex-direction:column; justify-content:center; opacity:0; }
    .scene .number { color:var(--accent); font-size:20px; font-weight:800; letter-spacing:5px; }
    .scene h2 { font-size:70px; line-height:1.04; margin-top:20px; max-width:1250px; }
    .scene .visual { margin-top:34px; max-width:1100px; padding:26px 30px; border-left:5px solid var(--accent); background:var(--card); color:#d4e4dc; font-size:30px; line-height:1.25; }
    .scene .narration { margin-top:22px; max-width:1040px; color:var(--muted); font-size:22px; }
    .end { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; text-align:center; background:#102d27; opacity:0; }
    .end h2 { font-size:82px; line-height:1.03; }
    .end p { margin-top:25px; color:#b7d8c9; font-size:28px; }
    .end b { color:var(--accent); }
  </style>
</head>
<body>
  <div id="root" data-composition-id="main" data-start="0" data-duration="__DURATION__" data-width="1920" data-height="1080">
    <div class="grid"></div><div class="orb"></div>
    <div class="topline clip" data-start="0" data-duration="__DURATION__"><span class="topline-inner"></span></div>
    <div class="hero clip" data-start="0" data-duration="2.2"><div class="hero-inner"><h1></h1><p></p></div></div>
    <div class="badge clip" data-start="0" data-duration="2.2"><span class="badge-inner"></span></div>
    <div class="progress clip" data-start="0" data-duration="__DURATION__"><i></i></div>
    __SCENES__
    <div class="end clip" data-start="__END_START__" data-duration="__END_DURATION__"><div class="end-inner"><h2>Make the idea<br><b>impossible to miss.</b></h2><p></p></div></div>
  </div>
  <script>
    const DATA = __DATA__;
    const root = document.querySelector('#root');
    document.querySelector('.topline-inner').textContent = DATA.topic.toUpperCase().slice(0, 48);
    document.querySelector('.hero h1').textContent = DATA.title;
    document.querySelector('.hero p').textContent = DATA.hook;
    document.querySelector('.badge-inner').textContent = `${DATA.scenes.length} SCENES · CREATIVE VIDEO`;
    document.querySelector('.end p').textContent = DATA.call_to_action;
    const tl = gsap.timeline({ paused: true });
    tl.fromTo('.orb', { scale: .7, opacity: .25 }, { scale: 1.15, opacity: 1, duration: 1.5, ease: 'power3.out' }, 0)
      .fromTo('.grid', { y: 80, opacity: 0 }, { y: 0, opacity: .17, duration: 1.2 }, 0)
      .fromTo('.topline-inner', { y: -18, opacity: 0 }, { y: 0, opacity: 1, duration: .5 }, .2)
      .fromTo('.hero-inner', { y: 35, opacity: 0 }, { y: 0, opacity: 1, duration: .8, ease: 'expo.out' }, .4)
      .fromTo('.badge-inner', { y: 18, opacity: 0 }, { y: 0, opacity: 1, duration: .5 }, 1.2)
      .fromTo('.progress i', { scaleX: 0 }, { scaleX: 1, duration: Math.max(1, Number(root.dataset.duration) - .5) }, .4);
    const sceneElements = [...document.querySelectorAll('.scene')];
    sceneElements.forEach((element, index) => {
      const start = Number(element.dataset.start);
      const end = start + Number(element.dataset.duration);
      tl.to('.hero-inner, .badge-inner', { opacity: 0, y: -24, duration: .3 }, start)
        .fromTo(element, { x: 90, opacity: 0 }, { x: 0, opacity: 1, duration: .55, ease: 'expo.out' }, start + .2)
        .fromTo(element.querySelector('.scene-inner'), { y: 22 }, { y: 0, duration: .5 }, start + .2)
        .to(element, { x: -35, opacity: 0, duration: .35 }, Math.max(start + .8, end - .35));
    });
    const endStart = Number(document.querySelector('.end').dataset.start);
    tl.fromTo('.end', { opacity: 0 }, { opacity: 1, duration: .45 }, endStart)
      .fromTo('.end-inner', { y: 28, scale: .97, opacity: 0 }, { y: 0, scale: 1, opacity: 1, duration: .7, ease: 'expo.out' }, endStart + .12);
    window.__timelines['main'] = tl;
  </script>
</body>
</html>'''


def _scene_markup(script: VideoScript, duration: float) -> tuple[str, float]:
    intro = 2.2
    ending = 1.5
    available = max(1.0, duration - intro - ending)
    slot = available / max(1, len(script.scenes))
    markup: list[str] = []
    for index, scene in enumerate(script.scenes):
        start = intro + index * slot
        visual = json.dumps(scene.visual, ensure_ascii=False).replace("</", "<\\/")
        narration = json.dumps(scene.narration, ensure_ascii=False).replace("</", "<\\/")
        markup.append(
            f'<div class="scene clip" data-start="{start:.3f}" data-duration="{slot:.3f}" data-track-index="1">'
            f'<div class="scene-inner"><div class="number">SCENE {scene.number:02d}</div>'
            f'<h2 class="visual-text"></h2><div class="visual narration-text"></div>'
            f'<div class="narration">A clear moment that moves the story forward.</div></div>'
            f'<script>document.currentScript.previousElementSibling.querySelector(".visual-text").textContent={visual};'
            f'document.currentScript.previousElementSibling.querySelector(".narration-text").textContent={narration};</script></div>'
        )
    return "\n".join(markup), intro + available


def render_hyperframes_video(script: VideoScript, script_id: int, duration_seconds: int = 10) -> Path:
    """Generate, validate, and render one HyperFrames composition."""
    duration = max(5, min(60, int(duration_seconds)))
    project_dir = HYPERFRAMES_ROOT / f"script_{script_id}"
    project_dir.mkdir(parents=True, exist_ok=True)
    scenes, end_start = _scene_markup(script, duration)
    data = json.dumps(asdict(script), ensure_ascii=False).replace("</", "<\\/")
    html = HTML_TEMPLATE.replace("__DURATION__", str(duration))
    html = html.replace("__END_START__", f"{end_start:.3f}")
    html = html.replace("__END_DURATION__", f"{max(.1, duration - end_start):.3f}")
    html = html.replace("__SCENES__", scenes).replace("__DATA__", data)
    (project_dir / "index.html").write_text(html, encoding="utf-8")
    (project_dir / "hyperframes.json").write_text('{"version":1}', encoding="utf-8")
    (project_dir / "meta.json").write_text(json.dumps({"name": f"AI Video Agent {script_id}"}, indent=2), encoding="utf-8")

    npx_command = "npx.cmd" if shutil.which("npx.cmd") else "npx"
    subprocess.run([npx_command, "--yes", "hyperframes", "lint"], cwd=project_dir, check=True, capture_output=True, text=True)
    subprocess.run([npx_command, "--yes", "hyperframes", "check", "--json"], cwd=project_dir, check=True, capture_output=True, text=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / f"hyperframes_script_{script_id}.mp4"
    subprocess.run([npx_command, "--yes", "hyperframes", "render", "-o", str(output_path)], cwd=project_dir, check=True, capture_output=True, text=True)
    if not output_path.exists():
        raise RuntimeError("HyperFrames did not produce an MP4.")
    return output_path
