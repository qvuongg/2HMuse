"""Mock UI selection/deletion and isolated busy-account guard; no real accounts touched."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright
html=(Path(__file__).resolve().parents[1]/'admin.html').read_text()
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True);page=b.new_page();pool=[dict(id=str(n),label=f'Account {n}',enabled=True,cookie_count=1) for n in range(1,5)];deleted=[];busy={'3'};errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  req=r.request;path=req.url.split('18610')[-1]
  if path=='/admin':return r.fulfill(content_type='text/html',body=html)
  if path=='/admin/accounts' and req.method=='GET':return r.fulfill(content_type='application/json',body=json.dumps({'accounts':pool}))
  if path.startswith('/admin/accounts/') and req.method=='DELETE':
   aid=path.rsplit('/',1)[-1]
   if aid in busy:return r.fulfill(status=409,content_type='application/json',body='{"detail":"Tài khoản đang chạy"}')
   deleted.append(aid);pool[:]=[a for a in pool if a['id']!=aid]
  return r.fulfill(content_type='application/json',body='{}')
 page.route('**/*',route);page.goto('http://127.0.0.1:18610/admin');page.wait_for_selector('.pool-account-select',state='attached')
 page.locator('.pool-account-select[data-account-id="1"]').check();page.locator('.pool-account-select[data-account-id="3"]').check()
 assert page.locator('#poolSelectAll').evaluate('(e)=>e.indeterminate')
 page.once('dialog',lambda d:d.dismiss());page.locator('#poolDeleteSelected').click();assert deleted==[]
 page.once('dialog',lambda d:d.accept());page.locator('#poolDeleteSelected').click();page.wait_for_function('!deletingPoolAccounts && accounts.length===3')
 assert deleted==['1'] and page.locator('.pool-account-select[data-account-id="3"]').is_checked()
 busy.clear();page.locator('#poolSelectAll').check();assert page.locator('.pool-account-select:checked').count()==3
 # Selection survives automatic list refresh.
 page.evaluate('loadPool()');page.wait_for_function('document.querySelectorAll(".pool-account-select:checked").length===3')
 page.once('dialog',lambda d:d.accept());page.locator('#poolDeleteAll').click();page.wait_for_function('!deletingPoolAccounts && accounts.length===0')
 assert set(deleted)=={'1','2','3','4'} and page.locator('#poolDeleteAll').is_disabled()
 assert not errors,errors;b.close()
print('PASS: multi-select, cancellation, busy failure, refresh persistence, delete all, empty state; mocked accounts only')
import test_generation_queue as fixture
case=fixture.GenerationQueueTests();case.setUp();app=fixture.app
try:
 aid=case.accounts[0]['id'];task=app.store.create_task('video','history must remain')
 app.ACCOUNT_POOL.busy_accounts.add(aid)
 try:app.del_account(aid)
 except app.HTTPException as e:assert e.status_code==409
 else:raise AssertionError('busy account deleted')
 assert app.store.get_account(aid)
 app.ACCOUNT_POOL.busy_accounts.remove(aid);assert app.del_account(aid)['deleted']
 assert app.store.get_task(task['id'])
 print('PASS: busy account protected; deleting an idle account preserves task history')
finally:case.tearDown();case.doCleanups()
