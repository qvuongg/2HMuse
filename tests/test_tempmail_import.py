"""Offline: smart credential import, inbox freshness, and OTP safety."""
import sys,time,json,tempfile,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.refresh_accounts_from_otp import parse_records,LoginStopped
from tools.tempmail_plus import TempMailPlusInbox,InboxNeedsAttention
raw='person@fexpost.com | private-password | https://tempmail.plus/en/#!'
r=parse_records(raw)[0]
assert r['provider']=='tempmail_plus' and r['create_if_missing']
assert 'private-password' not in str(r)
assert r['label']==parse_records(raw.upper().replace('HTTPS://TEMPMAIL.PLUS/EN/#!','https://tempmail.plus/en/#!'))[0]['label']
for bad in [raw+'\n'+raw,raw.replace('tempmail.plus','evil.invalid'),raw.replace('@fexpost.com','@unsupported.invalid')]:
 try:parse_records(bad)
 except ValueError:pass
 else:raise AssertionError('unsafe or duplicate source accepted')
# Two-column records share the same stable identity, including chat-escaped URLs.
for domain in ['fexbox.org','merepost.com','fextemp.com','mailbox.in.ua','mailto.plus','any.pink']:
 email='fixture@'+domain
 two=email+'|https://tempmail.plus/en/?'+email
 assert parse_records(two)[0]['label']==parse_records(email+'|unused|https://tempmail.plus/en/#!')[0]['label']
 assert parse_records(two.replace('https:',r'https\:')+'\\')[0]['email']==email
box=TempMailPlusInbox.__new__(TempMailPlusInbox);box.email='person@fexpost.com';box.seen=None
old={'mail_id':1,'from_mail':'login@muse.ai','subject':'code 111111','timestamp':time.time()-300}
fresh={'mail_id':2,'from_mail':'login@muse.ai','subject':'code 222222','timestamp':time.time()}
box.request=lambda path:{'result':True,'mail_list':[old]}
assert box.poll()=={'otp':''}
box.request=lambda path:({'result':True,'mail_list':[fresh,old]} if '/api/mails?' in path else {'result':True,'subject':'Muse login code 222222'})
assert box.poll()['otp']=='222222' and box.poll()['otp']==''
assert box.code({'html':'<script>111111</script><p>Code 222222</p>'})=='222222'
assert box.code({'text':'111111 or 222222'})==''
class Page:
 def js(self,*a,**k):return json.dumps({'result':False,'err':1021})
box.page=Page()
try:box.request=TempMailPlusInbox.request.__get__(box);box.request('/api/mails?email=fixture')
except InboxNeedsAttention:pass
else:raise AssertionError('protected inbox not stopped')
with tempfile.TemporaryDirectory() as home:
 os.environ.update(MUSE2API_HOME=home,MUSE2API_PROFILE_ROOT=home,MUSE2API_KEY='offline')
 import app
 from tools import refresh_accounts_from_otp as otp
 otp.login=lambda record:({'hatch_sess':'new-fixture'}, {}, 'assigned')
 app.email_login_start({'text':raw})
 for _ in range(100):
  state=app.email_login_status()
  if state['status']=='completed':break
  time.sleep(.01)
 assert state['done']==1 and state['results'][0]['ok']
 aid=state['results'][0]['id'];app.store.update_account(aid,enabled=False,video_completed_total=7)
 app.email_login_start({'text':raw})
 for _ in range(100):
  if app.email_login_status()['status']=='completed':break
  time.sleep(.01)
 assert len(app.store.list_accounts())==1
 account=app.store.get_account(aid)
 assert not account['enabled'] and account['video_completed_total']==7
 def stop(record):raise LoginStopped('Inbox needs verification')
 otp.login=stop
 app.email_login_start({'text':raw.replace('person@','another@')})
 for _ in range(100):
  if app.email_login_status()['status']=='completed':break
  time.sleep(.01)
 assert len(app.store.list_accounts())==1
 assert 'private-password' not in str(app.email_login_status())
print('PASS: credential detection, no password retention, fresh OTP only, protected inbox stop, add-after-login, preserve Disabled and counters')
