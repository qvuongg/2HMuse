"""Read-only file delivery; never sends a prompt or starts a video."""
import json,base64,tempfile,time,sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import MuseEngine
with tempfile.TemporaryDirectory() as home:
 engine=MuseEngine(SimpleNamespace(media_dir=home,profile_dir=home))
 data=b'\0\0\0\x18ftypmp42fixture';calls=[]
 class Page:
  def js(self,expr,**kw):
   calls.append(expr)
   return json.dumps({'size':len(data)} if '"fs.stat"' in expr else {'data_base64':base64.b64encode(data).decode(),'len':len(data)})
 engine.page=Page()
 probe=SimpleNamespace(stdout=json.dumps({'streams':[{'codec_type':'video','width':720,'height':1280}],'format':{'duration':'10'}}))
 with patch('engine.subprocess.run',return_value=probe):
  result=engine._read_existing_video_file('workspace/video-projects/test/final.mp4',time.time()+30)
 assert result and Path(result['path']).read_bytes()==data and result['via']=='existing-file'
 assert all('fs.read' in x or 'fs.stat' in x for x in calls)
 before=len(calls)
 assert engine._read_existing_video_file('workspace/../secret.mp4',time.time()+30) is None
 assert len(calls)==before
 class Broken(Page):
  def js(self,expr,**kw):
   if '"fs.read"' in expr:return json.dumps({'data_base64':'','len':0})
   return super().js(expr,**kw)
 engine.page=Broken()
 assert engine._read_existing_video_file('workspace/video-projects/test/final.mp4',time.time()+30) is None
 assert len(list(Path(home).glob('*.mp4')))==1
print('PASS: exact-file read, validation, traversal rejected, partial file removed; no generation')
