import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import MuseEngine
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(headless=True);page=b.new_page()
 page.set_content('''<form><button aria-label="Play video uploaded.mp4"><img src="https://test/input"></button></form>
 <div class="group/msg"><div class="hatch-agent-bubble-bg"><button aria-label="Play video output.mp4" data-pel-click="video_play_pause"><img src="https://test/poster"></button></div></div>
 <div data-hatch-video-wrapper data-hatch-video-poster="https://test/inline" role="button"><img src="https://test/inline"><video src="https://test/actual.mp4"></video></div>
 <video data-hatch-avatar-layer="ready" src="https://test/avatar.mp4"></video>''')
 found=json.loads(page.evaluate(MuseEngine._ATT_JS))
 assert {x['src'] for x in found}=={'https://test/poster','https://test/actual.mp4'},found
 assert all(x['videoWrapper'] for x in found),found
 assert page.evaluate(MuseEngine._OPEN_VIDEO_VIEWER_JS % json.dumps('https://test/poster'))=='clicked'
 page.evaluate('''for(const v of document.querySelectorAll('video')){Object.defineProperty(v,'videoWidth',{value:720});Object.defineProperty(v,'videoHeight',{value:1280});Object.defineProperty(v,'duration',{value:10});}''')
 resolved=json.loads(page.evaluate(MuseEngine._VIEWER_VIDEO_JS % json.dumps({'stale':[],'poster':'https://test/inline'})))
 assert resolved['src']=='https://test/actual.mp4',resolved
 assert json.loads(page.evaluate(MuseEngine._VIEWER_VIDEO_JS % json.dumps({'stale':['https://test/actual.mp4'],'poster':'https://test/inline'}))) is None
 # File attachment cards expose the exact sandbox path in their current React props.
 page.set_content('<button aria-label="Open animated video final.mp4"><img src="https://test/file-poster"></button>')
 page.evaluate("""()=>{const b=document.querySelector('button');b.__reactFiberFixture={memoizedProps:{},return:{memoizedProps:{src:'sandbox://workspace/video-projects/current/final.mp4'}}};}""")
 found=json.loads(page.evaluate(MuseEngine._ATT_JS))
 assert len(found)==1 and found[0]['filePath']=='workspace/video-projects/current/final.mp4',found
 b.close()
print('PASS: actual Play-video card, inline player, user uploads/avatar/stale sources excluded')
