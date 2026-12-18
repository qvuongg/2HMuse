"""Offline supplier account import. No credentials, OTP, login or generation requests sent."""
import os,sys,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as folder:
 os.environ.update(MUSE2API_HOME=folder,MUSE2API_PROFILE_ROOT=folder,MUSE2API_KEY='offline-test')
 import app
 raw='\ufeffID-1 | test@example.invalid | https\\://otp.example.invalid/read?email=test&key=DO-NOT-STORE | hatch_sess=raw%3Avalue%2Fkept; hatch_vml=optional\r\nID-2 | test2@example.invalid | https://otp.example.invalid/read?key=SECRET | hatch_sess=second'
 parsed=app.parse_batch(raw)
 assert parsed[0]==('ID-1',{'hatch_sess':'raw%3Avalue%2Fkept','hatch_vml':'optional'})
 result=app.add_account(app.AccountRequest(batch=raw))
 assert result['count']==2 and result['duplicate_count']==0
 app.store.mark_video_cooldown(result['added'][0]['id'],'video quota exhausted',mode='quota')
 repeated=app.add_account(app.AccountRequest(batch=raw));assert repeated['count']==0 and repeated['duplicate_count']==2
 assert app.store.get_account(result['added'][0]['id'])['enabled'] is False
 for path in Path(folder).rglob('*.json'):
  saved=path.read_text();assert 'DO-NOT-STORE' not in saved and 'example.invalid' not in saved
 single=app.add_account(app.AccountRequest(cookie_header='ID-3 | mail@example.invalid | https://otp.example.invalid/?key=x | hatch_sess=third'))
 assert single['count']==1 and single['added'][0]['label']=='ID-3'
 assert app.parse_batch('legacy | hatch_sess=fourth')[0][0]=='legacy'
 assert app.parse_batch('{\n "hatch_sess": "json-cookie"\n}')[0][1]=={'hatch_sess':'json-cookie'}
 assert app.parse_batch('# comment\nhatch_sess=plain')[0][1]['hatch_sess']=='plain'
 before=len(app.store.accounts)
 try:app.add_account(app.AccountRequest(batch='OK | mail@example.invalid | https://otp.invalid/?key=x | hatch_sess=valid\nBAD | mail2@example.invalid | https://otp.invalid/?key=HIDDEN | no cookie'))
 except app.HTTPException as e:assert e.status_code==400 and 'Dòng 2' in e.detail and 'HIDDEN' not in e.detail
 else:raise AssertionError('Malformed supplier line accepted')
 assert len(app.store.accounts)==before,'partial import on malformed file'
 # Validate the actual user file only against isolated storage; print no account data.
 if len(sys.argv)>1:
  data=Path(sys.argv[1]).read_text(encoding='utf-8-sig');r=app.add_account(app.AccountRequest(batch=data));assert r['count']==9
  again=app.add_account(app.AccountRequest(batch=data));assert again['count']==0 and again['duplicate_count']==9
  print('PASS: actual 9-line file imported once into temporary storage; 9 duplicates skipped; no network calls.')
 print('PASS: supplier/single/legacy/JSON, encoded cookies unchanged, OTP/email excluded, atomic validation, disabled accounts remain disabled.')
