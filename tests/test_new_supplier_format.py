"""New account TXT parsing in isolated storage; never logs credentials or contacts inboxes."""
import os,sys,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as home:
 os.environ.update(MUSE2API_HOME=home,MUSE2API_PROFILE_ROOT=home,MUSE2API_KEY='offline-test')
 import app
 text='person@example.invalid | https://toan59.site/inbox?email=person%40example.invalid | DO-NOT-SAVE-SECRET | hatch_sess=encoded%3Avalue; hatch_vml=vm-session'
 parsed=app.parse_batch(text)
 assert parsed[0][0].startswith('Muse-') and '@' not in parsed[0][0]
 assert parsed[0][1]=={'hatch_sess':'encoded%3Avalue','hatch_vml':'vm-session'}
 assert app.parse_batch(text.replace('person%40','person@'))==parsed
 r=app.add_account(app.AccountRequest(batch=text));aid=r['added'][0]['id']
 app.store.update_account(aid,enabled=False)
 r=app.add_account(app.AccountRequest(batch=text));assert r['duplicate_count']==1 and not app.store.get_account(aid)['enabled']
 saved=Path(home,'data/accounts.json')
 for file in Path(home).rglob('*.json'):
  data=file.read_text();assert 'DO-NOT-SAVE-SECRET' not in data and 'person@example.invalid' not in data and 'toan59.site' not in data
 old=app.parse_batch('OLD-ID | person@example.invalid | https://otp.example.invalid | hatch_sess=old')
 assert old==[('OLD-ID',{'hatch_sess':'old'})]
 try:app.parse_batch(text.rsplit('|',1)[0])
 except ValueError:pass
 else:raise AssertionError('missing cookie accepted')
 if len(sys.argv)>1:
  raw=Path(sys.argv[1]).read_text(encoding='utf-8-sig');rows=[r for r in raw.splitlines() if r.strip()]
  parsed=app.parse_batch(raw);assert len(parsed)==len(rows)==13
  for (_,cookies),line in zip(parsed,rows):
   assert cookies==app.parse_cookie_text(line.split('|',3)[3].strip())
   assert cookies.get('hatch_sess')
  r=app.add_account(app.AccountRequest(batch=raw));assert r['count']==13
  again=app.add_account(app.AccountRequest(batch=raw));assert again['duplicate_count']==13
  print('PASS: actual 13-line file imported only into temporary storage; exact cookies, duplicates skipped')
 print('PASS: both formats, encoded values unchanged, no inbox/code persisted, Disabled preserved')
