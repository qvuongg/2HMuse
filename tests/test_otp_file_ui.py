"""Choosing credentials does nothing until explicit import; routes to OTP login."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
html=(Path(__file__).resolve().parents[1]/'admin.html').read_text()
raw=r'person@fexpost.com|https\://tempmail.plus/en/?person@fexpost.com'
with sync_playwright() as p:
 b=p.chromium.launch(headless=True);page=b.new_page();errors=[];posts=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 def route(r):
  q=r.request
  if q.url.endswith('/admin'):return r.fulfill(content_type='text/html',body=html)
  if q.method=='POST':posts.append((q.url,q.post_data_json))
  body={'accounts':[],'stats':{}}
  if q.url.endswith('/admin/email-login'):body={'status':'completed','done':1,'total':1,'results':[{'label':'Muse-fixture','ok':True,'workspace':'assigned'}]}
  return r.fulfill(content_type='application/json',body=json.dumps(body))
 page.route('**/*',route);page.goto('http://127.0.0.1:18610/admin')
 page.locator('button[data-t="cookie"]').click();page.locator('[data-copt="cli"]').click()
 page.locator('#mAccountFile').set_input_files({'name':'11.txt','mimeType':'text/plain','buffer':raw.encode()})
 page.wait_for_function('document.getElementById("mImportButton").textContent.includes("OTP")')
 assert not posts
 page.locator('#mImportButton').click()
 page.wait_for_function('document.getElementById("accountFileMessage").textContent.includes("hợp lệ")')
 assert len(posts)==1 and posts[0][0].endswith('/admin/email-login') and posts[0][1]['text']=='person@fexpost.com||https://tempmail.plus/en/?person@fexpost.com'
 assert page.locator('#mCookie').input_value()=='' and not errors,errors
 b.close()
print('PASS: file detection, explicit start, OTP route, clear credentials, no JS errors')
