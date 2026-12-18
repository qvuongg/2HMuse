"""Offline OTP import and account-state preservation; no upstream login."""
import os,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools import refresh_accounts_from_otp as otp
raw='ID | person@example.invalid | https://otp.haiproxy.top/read?email=person%40example.invalid&key=test | hatch_sess=old'
assert otp.parse_records(raw)[0]['email']=='person@example.invalid'
for bad in [raw.replace('otp.haiproxy.top','evil.invalid'),raw+'\n'+raw,raw.replace('person%40','other%40')]:
 try:otp.parse_records(bad)
 except ValueError:pass
 else:raise AssertionError('invalid record accepted')
with tempfile.TemporaryDirectory() as home:
 os.environ.update(MUSE2API_HOME=home,MUSE2API_PROFILE_ROOT=home,MUSE2API_KEY='offline')
 import app
 result=app.add_account(app.AccountRequest(batch='ID | hatch_sess=old'))
 aid=result['added'][0]['id'];app.store.update_account(aid,enabled=False,video_completed_total=7)
 otp.login=lambda record:({'hatch_sess':'new'}, {}, 'unavailable')
 app.email_login_start({'text':raw})
 for _ in range(100):
  status=app.email_login_status()
  if status.get('status')=='completed':break
  time.sleep(.01)
 assert status['done']==1 and status['results'][0]['ok']
 a=app.store.get_account(aid)
 assert not a['enabled'] and a['video_completed_total']==7
 assert a['auth_valid'] and a['workspace_status']=='unavailable' and a['ok'] is None
 assert 'example.invalid' not in str(status) and 'hatch_sess' not in str(status)
 otp.login=lambda record:({'hatch_sess':'new'}, {}, 'checkpoint_required')
 app.email_login_start({'text':raw})
 for _ in range(100):
  if app.email_login_status().get('status')=='completed':break
  time.sleep(.01)
 app.store.update_account(aid,enabled=True)
 assert app.store.get_account(aid)['ok'] is False
 assert app.store.pick_account() is None
 print('PASS: validation, OTP worker, secret-free result, disabled and video counts preserved')
