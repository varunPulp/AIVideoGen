"""Create a creative Huashu Motion video from a stored storyboard."""

from dataclasses import asdict
import json
from pathlib import Path
import shutil
import subprocess

from script_generator import VideoScript


PROJECT_ROOT = Path(__file__).resolve().parents[2]
HUASHU_ROOT = PROJECT_ROOT / "huashu_projects"
TEMPLATE_VENDOR = PROJECT_ROOT / "huashu_solar_demo" / "vendor"
TEMPLATE_FONTS = PROJECT_ROOT / "huashu_solar_demo" / "assets" / "fonts"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "output_videos"


HTML_TEMPLATE = r'''<!doctype html>
<html lang="en" data-composition-variables='[{"id":"accent","type":"color","label":"Accent","default":"#6ee7b7"}]'>
<head>
<meta charset="utf-8"><title>AI Video Agent Creative Film</title>
<script src="vendor/gsap.min.js"></script>
<style>
@font-face{font-family:Agent;src:url("assets/fonts/NotoSansSC-500.woff")}@font-face{font-family:Agent;src:url("assets/fonts/NotoSansSC-900.woff");font-weight:900}
*{box-sizing:border-box}html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#07111d;font-family:Agent,Arial,sans-serif}#film{position:relative;width:100%;height:100%;overflow:hidden;color:#ecfdf5;background:#07111d}.glow{position:absolute;width:780px;height:780px;border-radius:50%;right:-180px;top:-310px;background:radial-gradient(circle,#6ee7b755,transparent 66%);filter:blur(8px)}.grid{position:absolute;inset:0;opacity:.18;background-image:linear-gradient(#9fe8c51a 1px,transparent 1px),linear-gradient(90deg,#9fe8c51a 1px,transparent 1px);background-size:80px 80px;transform:perspective(700px) rotateX(58deg) scale(1.5);transform-origin:center bottom}.top{position:absolute;left:90px;top:72px;color:#6ee7b7;letter-spacing:6px;font-size:18px;font-weight:900}.headline{position:absolute;left:90px;top:150px;width:980px;font-size:86px;line-height:1.02;letter-spacing:-4px;font-weight:900;opacity:0}.hook{position:absolute;left:96px;top:390px;width:760px;color:#b8c9c3;font-size:30px;line-height:1.25;opacity:0}.badge{position:absolute;right:110px;bottom:110px;border:1px solid #6ee7b766;border-radius:99px;padding:13px 20px;color:#6ee7b7;letter-spacing:2px;font-size:16px;opacity:0}.scene{position:absolute;inset:0;padding:110px 110px;opacity:0;transform:translateX(80px)}.scene .number{color:#6ee7b7;font-size:22px;letter-spacing:4px;font-weight:900}.scene h2{font-size:64px;line-height:1.05;max-width:1100px;margin:18px 0;color:#f0fdf4}.scene .visual{margin-top:32px;padding:26px 30px;border-left:5px solid #6ee7b7;background:#102333;color:#c5d7d0;font-size:28px;max-width:1050px}.scene .narration{margin-top:24px;color:#89a49a;font-size:21px;max-width:1000px}.end{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;background:#102333;opacity:0}.end h2{font-size:78px;line-height:1.05;margin:0;color:#f0fdf4}.end p{font-size:25px;color:#a9c9bc;margin-top:22px}.end b{color:#6ee7b7}.line{position:absolute;left:90px;right:90px;bottom:62px;height:3px;background:#173346;transform-origin:left}.line i{display:block;width:18%;height:100%;background:#6ee7b7;transform:scaleX(0);transform-origin:left}
</style></head><body><div id="film" data-composition-id="agent-film" data-width="1920" data-height="1080"><div class="glow"></div><div class="grid"></div><div class="top" id="top"></div><div class="headline" id="headline"></div><div class="hook" id="hook"></div><div class="badge" id="badge"></div><div id="scenes"></div><section class="end" id="end"><div><h2 id="endTitle"></h2><p id="endText"></p></div></section><div class="line"><i></i></div></div>
<script>
const DATA=__DATA__;
document.querySelector('#top').textContent=DATA.topic.toUpperCase().slice(0,48);
document.querySelector('#headline').textContent=DATA.title;
document.querySelector('#hook').textContent=DATA.hook;
document.querySelector('#badge').textContent=`${DATA.scenes.length} SCENES · CREATIVE EXPLAINER`;
document.querySelector('#endTitle').innerHTML='Make the idea<br><b>impossible to miss.</b>';
document.querySelector('#endText').textContent=DATA.call_to_action;
const holder=document.querySelector('#scenes');
DATA.scenes.forEach((scene,index)=>{const el=document.createElement('article');el.className='scene';el.id=`scene-${index}`;el.innerHTML=`<div class="number">SCENE ${String(scene.number).padStart(2,'0')}</div><h2>${scene.visual}</h2><div class="visual">${scene.narration}</div><div class="narration">One clear moment. One memorable message.</div>`;holder.appendChild(el)});
const tl=gsap.timeline({paused:true,defaults:{ease:'power3.out'}});tl.addLabel('scene:intro',0).fromTo('.glow',{scale:.7,opacity:.3},{scale:1.15,opacity:1,duration:1.6},0).fromTo('.grid',{y:90,opacity:0},{y:0,opacity:.18,duration:1.4},0).fromTo('#top',{y:-18,opacity:0},{y:0,opacity:1,duration:.55},.25).fromTo('#headline',{y:35,opacity:0},{y:0,opacity:1,duration:.85,ease:'expo.out'},.45).fromTo('#hook',{y:24,opacity:0},{y:0,opacity:1,duration:.7},1).fromTo('#badge',{y:20,opacity:0},{y:0,opacity:1,duration:.6},1.3).fromTo('.line i',{scaleX:0},{scaleX:1,duration:1.1},1.2);
let at=2.4;const hold=Math.max(1.8,Math.min(3.4,7/DATA.scenes.length));DATA.scenes.forEach((scene,index)=>{tl.addLabel(`scene:${index+1}`,at).to('#headline,#hook,#badge',{opacity:0,y:-24,duration:.32},at).fromTo(`#scene-${index}`,{x:80,opacity:0},{x:0,opacity:1,duration:.62,ease:'expo.out'},at+.22).to(`#scene-${index}`,{x:-40,opacity:0,duration:.42},at+hold-.42);at+=hold});tl.addLabel('scene:end',at).fromTo('#end',{opacity:0},{opacity:1,duration:.5},at).fromTo('#end h2',{y:25,scale:.96,opacity:0},{y:0,scale:1,opacity:1,duration:.75,ease:'expo.out'},at+.15).fromTo('#end p',{y:15,opacity:0},{y:0,opacity:1,duration:.5},at+.72).to({}, {duration:1.4});if(typeof OM.music==='function')OM.music({product:'software',brand:'AI Video Agent',drop:'reveal',ending:'button',energy:{hero:.7,reveal:1,end:.25}});window.__timelines['agent-film']=tl;
</script></body></html>'''


def render_creative_video(script: VideoScript, script_id: int) -> Path:
    """Build and render a fresh Huashu composition for this script."""
    project_dir = HUASHU_ROOT / f"script_{script_id}"
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    shutil.copytree(TEMPLATE_VENDOR, project_dir / "vendor", dirs_exist_ok=True)
    shutil.copytree(TEMPLATE_FONTS, project_dir / "assets" / "fonts", dirs_exist_ok=True)
    data = json.dumps(asdict(script), ensure_ascii=False).replace("</", "<\\/")
    (project_dir / "index.html").write_text(HTML_TEMPLATE.replace("__DATA__", data), encoding="utf-8")
    (project_dir / "treatment.md").write_text(
        f"# Creative Huashu treatment\n\nTopic: {script.topic}\n\nA kinetic, scene-based motion film generated from the approved storyboard.\n",
        encoding="utf-8",
    )

    npx_command = "npx.cmd" if shutil.which("npx.cmd") else "npx"
    subprocess.run([npx_command, "--yes", "huashu-motion", "check", str(project_dir)], check=True, capture_output=True, text=True)
    subprocess.run([npx_command, "--yes", "huashu-motion", "render", str(project_dir)], check=True, capture_output=True, text=True)
    renders = sorted((project_dir / "out").glob("*.mp4"), key=lambda path: path.stat().st_mtime, reverse=True)
    if not renders:
        raise RuntimeError("Huashu did not produce an MP4.")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / f"huashu_script_{script_id}.mp4"
    shutil.copy2(renders[0], output_path)
    return output_path
