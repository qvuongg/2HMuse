"""Nine-column supplier export; no network, credentials or real account writes."""
import json,os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as home:
 os.environ.update(MUSE2API_HOME=home,MUSE2API_PROFILE_ROOT=home,MUSE2API_KEY='offline')
 import app
 cookies=[dict(name='hatch_sess',value='raw%3Asession',domain='.muse.ai',path='/'),dict(name='hatch_native_auth_device',value='domain-device',domain='.muse.ai'),dict(name='hatch_native_auth_device',value='host-device',domain='muse.ai'),dict(name='other-site-session',value='DO-NOT-COPY',domain='.meta.com')]
 raw='user@example.invalid|DO-NOT-SAVE-PASSWORD|NO_2FA|DO-NOT-SAVE-CODE|0B|uses:0/30|rem:3|vm:RUNNING|'+json.dumps(cookies)
 parsed=app.parse_batch(raw);label,values=parsed[0]
 assert values=={'hatch_sess':'raw%3Asession','hatch_native_auth_device':'host-device'}
 assert app.parse_cookie_text(json.dumps(cookies,indent=2))==values
 assert app.parse_batch(json.dumps(cookies,indent=2))==[('',values)]
 r=app.add_account(app.AccountRequest(batch=raw));aid=r['added'][0]['id'];app.store.update_account(aid,enabled=False,video_completed_total=7)
 assert app.add_account(app.AccountRequest(batch=raw))['duplicate_count']==1
 a=app.store.get_account(aid);assert not a['enabled'] and a['video_completed_total']==7 and app.store.VIDEO_ACCOUNT_LIMIT==12
 for p in Path(home).rglob('*.json'):
  text=p.read_text();assert all(v not in text for v in ('DO-NOT-SAVE','DO-NOT-COPY','user@example.invalid','uses:','vm:RUNNING'))
 for bad in [raw.rsplit('|',1)[0]+'|[broken',raw.rsplit('|',1)[0]+'|[]']:
  try:app.parse_batch(bad)
  except ValueError:pass
  else:raise AssertionError('invalid cookie accepted')
 if len(sys.argv)>1:
  text=Path(sys.argv[1]).read_text(encoding='utf-8-sig');parsed=app.parse_batch(text);assert len(parsed)==1 and parsed[0][1].get('hatch_sess')
  expected=app.parse_cookie_text(text.strip().split('|',8)[8]);assert parsed[0][1]==expected
  r=app.add_account(app.AccountRequest(batch=text));assert r['count']==1
  assert app.add_account(app.AccountRequest(batch=text))['duplicate_count']==1
  print('PASS: actual supplied file imported into temporary storage only; Muse cookies parsed exactly')
 print('PASS: JSON export, host-cookie precedence, foreign domains excluded, secret fields ignored, duplicate/Disabled/budget preservation')
