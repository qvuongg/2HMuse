from pathlib import Path
import json
from playwright.sync_api import sync_playwright
html=(Path(__file__).resolve().parents[1]/'admin.html').read_text()
raw='ID-1 | one@example.invalid | https://otp.example.invalid/?key=not-a-cookie | hatch_sess=fixture%3Aunchanged\r\nID-2 | two@example.invalid | https://otp.example.invalid/ | hatch_sess=fixture-two'
with sync_playwright() as p:
 b=p.chromium.launch(headless=True);page=b.new_page();errors=[];requests=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  q=r.request
  if q.url.endswith('/admin'):return r.fulfill(content_type='text/html',body=html)
  if q.url.endswith('/admin/accounts') and q.method=='POST':
   requests.append(q.post_data_json);return r.fulfill(content_type='application/json',body=json.dumps({'count':2,'duplicate_count':0}))
  return r.fulfill(content_type='application/json',body=json.dumps({'accounts':[],'stats':{}}))
 page.route('**/*',route);page.goto('http://127.0.0.1:18610/admin')
 page.locator('button[data-t="cookie"]').click()
 page.locator('[data-copt="cli"]').click()
 page.locator('#mAccountFile').set_input_files({'name':'accounts.txt','mimeType':'text/plain','buffer':('\ufeff'+raw).encode()})
 page.wait_for_function('document.getElementById("accountFileMessage").textContent.includes("2 dòng")')
 assert page.locator('#mCookie').input_value()==raw.replace('\r\n','\n')
 page.locator('button[onclick="addAccount(true)"]').click()
 page.wait_for_function('document.getElementById("accountFileMessage").textContent.includes("Hoàn tất")')
 assert len(requests)==1 and requests[0]['batch']==raw.replace('\r\n','\n')
 assert page.locator('#mCookie').input_value()==''
 extended='three@example.invalid|password-fixture|NO_2FA|code-fixture|0B|uses:0/30|rem:3|vm:RUNNING|'+json.dumps([{'name':'hatch_sess','value':'fixture%3Awith|pipe','domain':'.muse.ai'}])
 page.locator('#mAccountFile').set_input_files({'name':'new-format.txt','mimeType':'text/plain','buffer':extended.encode()})
 page.wait_for_function('document.getElementById("accountFileMessage").textContent.includes("1 dòng")')
 page.locator('button[onclick="addAccount(true)"]').click()
 page.wait_for_function('document.getElementById("accountFileMessage").textContent.includes("Hoàn tất")')
 assert requests[-1]['batch']==extended and len(requests)==2
 assert page.locator('#mCookie').input_value()==''
 assert not errors,errors
 b.close()
print('PASS: TXT upload, BOM/CRLF, supplier format unchanged, explicit import, success count and clearing credentials.')
