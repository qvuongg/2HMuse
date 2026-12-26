from playwright.sync_api import sync_playwright
from pathlib import Path
import base64,json
html=(Path(__file__).resolve().parents[1] / 'admin.html').read_text()
png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jGmcAAAAASUVORK5CYII=')
with sync_playwright() as p:
 b=p.chromium.launch(headless=True);page=b.new_page(accept_downloads=True)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 failed_tasks=set();posts=[];zip_ids=[];zip_suffixes=[];zip_names=[];fail_poll=[True];hold_retry=[None];active=set();peak=[0]
 def handle(route):
  req=route.request;url=req.url
  if url.endswith('/admin'):return route.fulfill(content_type='text/html',body=html)
  if url.endswith('/v1/videos') and req.method=='POST':
   data=req.post_data_json;posts.append(data);active.add(f'task-{len(posts)}');peak[0]=max(peak[0],len(active))
   return route.fulfill(content_type='application/json',body=json.dumps({'id':f'task-{len(posts)}'}))
  if '/v1/videos/task-' in url:
   if url.rsplit('/',1)[-1] in failed_tasks:return route.fulfill(content_type='application/json',body='{"status":"failed","error":"fixture failure"}')
   if fail_poll[0]:return route.fulfill(status=503,body='temporary')
   if hold_retry[0] is not None and len(posts)<hold_retry[0] and int(url.rsplit('-',1)[-1])>hold_retry[0]-6:return route.fulfill(content_type='application/json',body='{"status":"processing"}')
   active.discard(url.rsplit('/',1)[-1])
   return route.fulfill(content_type='application/json',body='{"status":"completed"}')
  if url.endswith('/v1/video-batch/download'):
   zip_ids.extend(req.post_data_json['task_ids']);zip_suffixes.append(req.post_data_json.get('filename_suffix',''));zip_names.append(req.post_data_json.get('output_names'))
   return route.fulfill(content_type='application/zip',body=b'zip-fixture')
  return route.fulfill(content_type='application/json',body='{}')
 page.route('**/*',handle);page.goto('http://127.0.0.1:18610/admin')
 page.evaluate("""() => {window.nativeTimeout=setTimeout;window.setTimeout=(fn,ms,...args)=>nativeTimeout(fn,ms===4000?1:ms,...args)}""")
 page.locator('button[data-t=play]').click()
 prompts=[f'Prompt {i} cinematic action.\nSecond sentence for {i}.' for i in range(1,26)]
 page.locator('#batchPrompts').set_input_files({'name':'prompts.txt','mimeType':'text/plain','buffer':('\ufeff'+'\r\n\r\n'.join(x.replace('\n','\r\n') for x in prompts)).encode()})
 # webkitdirectory is normally supplied by the OS folder chooser; construct the same FileList.
 page.evaluate("""data => {const dt=new DataTransfer();for(let i=1;i<=25;i++){const bytes=Uint8Array.from(atob(data),x=>x.charCodeAt(0));const f=new File([bytes,String(i)],i+'.png',{type:'image/png'});Object.defineProperty(f,'webkitRelativePath',{value:'images/'+i+'.png'});dt.items.add(f)}document.getElementById('batchImages').files=dt.files;}""",base64.b64encode(png).decode())
 page.locator('#batchCheck').click();page.wait_for_function('videoBatch && videoBatch.rows.length===25')
 page.wait_for_function('document.querySelectorAll("#batchRows tr").length===25')
 assert page.locator('#batchRows tr').count()==25
 page.locator('#batchStart').click()
 page.wait_for_function('!videoBatchRunning && videoBatch.rows[0].taskId')
 assert 1<=len(posts)<=6 and 'tạm dừng' in page.locator('#batchMessage').inner_text()
 fail_poll[0]=False
 with page.expect_download() as dl:
  page.locator('#batchStart').click()
  page.wait_for_function('!videoBatchRunning && videoBatch.rows.every(r=>r.status==="completed")')
 assert dl.value.suggested_filename=='muse-videos.zip'
 assert len(posts)==25 and len(zip_ids)==25
 assert peak[0]<=6
 assert sorted(x['prompt'] for x in posts)==sorted(prompts)
 assert all(x['output_name']==str(int(x['prompt'].split()[1]))+'.mp4' for x in posts)
 assert all(x['images'][0]['url']=='data:image/png;base64,'+base64.b64encode(png+str(int(x['prompt'].split()[1])).encode()).decode() for x in posts)
 assert len({x['video_group'] for x in posts})==3
 assert all(x['video_group'].endswith(':'+str((int(x['prompt'].split()[1])-1)//12)) for x in posts)
 # Re-check same files restores IDs, no generation on resumed completed batch.
 page.locator('#batchCheck').click();page.wait_for_function('videoBatch && videoBatch.rows.every(r=>r.status==="completed")')
 with page.expect_download():page.locator('#batchStart').click()
 assert len(posts)==25
 # Mixed German/Czech folder: Czech must use only suffixed files and a separate checkpoint.
 page.evaluate("""data => {const dt=new DataTransfer();for(let i=1;i<=25;i++)for(const suffix of ['', 'a']){const bytes=Uint8Array.from(atob(data[suffix?'cs':'de']),x=>x.charCodeAt(0));const f=new File([bytes,String(i)],i+suffix+'.png',{type:'image/png'});Object.defineProperty(f,'webkitRelativePath',{value:'images/'+i+suffix+'.png'});dt.items.add(f)}document.getElementById('batchImages').files=dt.files;}""",{'de':base64.b64encode(png).decode(),'cs':base64.b64encode(png+b'cs').decode()})
 page.locator('#batchLanguage').select_option('cs')
 page.locator('#batchCheck').click();page.wait_for_function('videoBatch && videoBatch.rows.length===25')
 assert page.evaluate('videoBatch.rows.every(x=>x.status==="pending" && x.imageName.endsWith("a.png"))')
 assert '25a.mp4' in page.locator('#batchRows').inner_text()
 with page.expect_download() as cs_download:
  page.locator('#batchStart').click()
  page.wait_for_function('!videoBatchRunning && videoBatch.rows.every(r=>r.status==="completed")')
 assert len(posts)==50 and cs_download.value.suggested_filename=='muse-videos-cs.zip'
 assert zip_suffixes[-1]=='a'
 assert all(x['output_name']==str(int(x['prompt'].split()[1]))+'a.mp4' for x in posts[25:])
 assert all(x['images'][0]['url']=='data:image/png;base64,'+base64.b64encode(png+b'cs'+str(int(x['prompt'].split()[1])).encode()).decode() for x in posts[25:])
 page.locator('#batchLanguage').select_option('de');page.locator('#batchCheck').click()
 page.wait_for_function('videoBatch && videoBatch.rows.every(r=>r.status==="completed")')
 assert page.evaluate('videoBatch.rows.every(x=>!x.imageName.endsWith("a.png"))')
 # Completed jobs automatically uncheck and cannot be regenerated.
 assert page.locator('#batchRows input[type=checkbox]:checked').count()==0
 assert page.locator('#batchRows input[type=checkbox]:disabled').count()==25
 # A user can omit videos done outside this checkpoint; only selected rows submit.
 page.evaluate("""() => {for(const row of videoBatch.rows.slice(0,3)){row.status='pending';row.taskId=null;row.selected=true;}saveVideoBatch();renderVideoBatch();}""")
 page.get_by_role('checkbox',name='Chọn video 2',exact=True).uncheck()
 assert page.evaluate('videoBatch.rows[1].selected===false')
 page.locator('#batchCheck').click();page.wait_for_function('videoBatch && videoBatch.rows[1].selected===false')
 before=len(posts)
 page.locator('#batchStart').click();page.wait_for_function('!videoBatchRunning && videoBatch.rows[0].status==="completed" && videoBatch.rows[2].status==="completed"')
 assert len(posts)==before+2
 assert sorted(x['prompt'] for x in posts[before:])==sorted([prompts[0],prompts[2]])
 assert page.evaluate('videoBatch.rows[1].status==="pending" && !videoBatch.rows[1].taskId')
 assert page.locator('#batchRows input[type=checkbox]:checked').count()==0
 page.locator('#batchSelectRemaining').click()
 assert page.locator('#batchRows input[type=checkbox]:checked').count()==1
 page.locator('#batchSelectNone').click()
 assert page.locator('#batchRows input[type=checkbox]:checked').count()==0
 # Six scattered failures must launch together, even though only three lie in rows 1..6.
 retry_numbers=[2,4,5,7,19,22]
 page.evaluate("""numbers=>{for(const r of videoBatch.rows){r.status=numbers.includes(r.number)?'failed':'completed';r.selected=false;}saveVideoBatch();renderVideoBatch();}""",retry_numbers)
 failed_tasks.update(page.evaluate("videoBatch.rows.filter(r=>r.status==='failed'&&r.taskId).map(r=>r.taskId)"))
 before=len(posts);hold_retry[0]=before+6
 page.once('dialog',lambda d:d.accept());page.locator('#batchRetry').click()
 page.wait_for_function('document.querySelectorAll("#batchRows input[type=checkbox]:checked").length===6')
 with page.expect_download():
  page.locator('#batchStart').click();page.wait_for_function('!videoBatchRunning && videoBatch.rows.every(r=>r.status==="completed")')
 hold_retry[0]=None
 assert len(posts)==before+6
 assert sorted(x['output_name'] for x in posts[before:])==sorted(str(n)+'.mp4' for n in retry_numbers)
 assert len({x['video_group'] for x in posts[before:]})==1
 # Partial ZIP remains available while the rest are running; preserve gaps and numbering.
 before=len(posts)
 page.evaluate("""() => {videoBatchRunning=true;for(const row of videoBatch.rows){row.status=[2,8,20].includes(row.number)?'running':'completed';row.taskId='partial-'+row.number;}renderVideoBatch();}""")
 assert page.locator('#batchDownload').is_enabled()
 with page.expect_download():page.locator('#batchDownload').click()
 assert zip_ids[-22:]==['partial-'+str(n) for n in range(1,26) if n not in (2,8,20)]
 assert zip_names[-1]==[str(n)+'.mp4' for n in range(1,26) if n not in (2,8,20)]
 assert len(posts)==before
 page.evaluate("videoBatchRunning=false")
 # Custom wrapper is transmitted separately and creates its own resumable checkpoint.
 page.locator('#batchCustomTemplate').check()
 template='Use this image. {duration}s {aspect_ratio}. {prompt}'
 page.locator('#batchPromptTemplate').fill(template)
 page.locator('#batchCheck').click();page.wait_for_function('videoBatch && videoBatch.promptTemplate!==null')
 assert page.evaluate('videoBatch.rows.every(r=>r.status==="pending")')
 page.locator('#batchSelectNone').click();page.get_by_role('checkbox',name='Chọn video 1',exact=True).check()
 before=len(posts)
 page.locator('#batchStart').click();page.wait_for_function('!videoBatchRunning && videoBatch.rows[0].status==="completed"')
 assert len(posts)==before+1 and posts[-1]['prompt_template']==template
 assert posts[-1]['prompt']==prompts[0]
 page.locator('#batchCheck').click();page.wait_for_function('videoBatch && videoBatch.rows[0].status==="completed"')
 assert len(posts)==before+1
 page.locator('#batchPromptTemplate').fill('missing placeholder')
 page.locator('#batchCheck').click();page.wait_for_function('document.getElementById("batchMessage").textContent.includes("{prompt}")')
 assert page.locator('#batchStart').is_disabled()
 # Parser and validation regressions.
 page.locator('#batchCustomTemplate').uncheck()
 assert page.evaluate("parseVideoPrompts('one\\ntwo','lines')")==['one','two']
 page.evaluate("document.getElementById('batchImages').files=new DataTransfer().files")
 page.locator('#batchCheck').click();page.wait_for_function('document.getElementById("batchMessage").textContent.includes("Thiếu ảnh")')
 assert page.locator('#batchStart').is_disabled()
 assert not errors,errors
 print('PASS: 25 matched image/prompt jobs, polling failure/resume without duplicate POST, isolated task IDs and 12-prompt account groups, ZIP, checkpoint reload, multiline/CRLF/BOM parser, missing images. No real generation.')
 b.close()
