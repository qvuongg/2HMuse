"""Paused previews must retain discoverable attachments and downloadable bytes."""
import sys,json,base64,subprocess,tempfile,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import MuseEngine,VIDEO_PREVIEW_GUARD_JS
# Real local MP4 fixture; no remote media or generation request.
with tempfile.TemporaryDirectory() as directory:
 path=Path(directory)/'fixture.mp4'
 command=(['ffmpeg'] if shutil.which('ffmpeg') else ['docker','exec','muse2api','ffmpeg'])
 data=subprocess.check_output(command+['-loglevel','error','-f','lavfi','-i','color=c=black:s=32x32:d=1','-an','-c:v','libx264','-pix_fmt','yuv420p','-movflags','frag_keyframe+empty_moov','-f','mp4','pipe:1'])
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,args=['--autoplay-policy=no-user-gesture-required'])
  page=browser.new_page();page.add_init_script(VIDEO_PREVIEW_GUARD_JS)
  page.goto('data:text/html,<body></body>')
  original='data:video/mp4;base64,'+base64.b64encode(data).decode()
  source=original
  source=page.evaluate('''async src=>{src=URL.createObjectURL(await (await fetch(src)).blob());const v=document.createElement('video');v.src=src;v.autoplay=true;v.loop=true;v.muted=true;const wrap=document.createElement('div');wrap.setAttribute('data-hatch-video-wrapper','');document.body.append(wrap);wrap.append(v);window.v=v;return src;}''',source)
  page.wait_for_function('v.readyState>=1 && !v.autoplay')
  assert page.evaluate('v.paused')
  page.evaluate('v.play()');assert page.evaluate('v.paused')
  page.evaluate('v.autoplay=true');page.wait_for_function('!v.autoplay');assert page.evaluate('v.paused')
  found=json.loads(page.evaluate(MuseEngine._ATT_JS));assert any(x['src']==source for x in found)
  assert page.evaluate('(async()=> (await (await fetch(v.currentSrc)).arrayBuffer()).byteLength)()')==len(data)
  # Existing playing tabs can be patched without a reload or source replacement.
  existing=browser.new_page();existing.goto('data:text/html,<body></body>')
  existing.evaluate('''src=>{window.v=document.createElement('video');v.src=src;v.muted=true;v.loop=true;document.body.append(v);v.play();}''',original)
  existing.wait_for_function('!v.paused')
  existing.evaluate(VIDEO_PREVIEW_GUARD_JS);assert existing.evaluate('v.paused && v.src')==original
  existing.evaluate(VIDEO_PREVIEW_GUARD_JS);assert existing.evaluate('v.paused')
  browser.close()
print('PASS: new/existing previews paused, repeated play blocked, source/metadata/attachment detection and video fetch preserved')
