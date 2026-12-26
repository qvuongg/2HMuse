"""Server states replace stale browser processing states without generation."""
import json,sys,tempfile,os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True);page=b.new_page();errors=[];posts=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 states={'done':{'status':'completed','result':{'url':'/v1/media/1.mp4'}},'bad':{'status':'failed','error':'server failure'},'queued':{'status':'queued'},'missing':404,'offline':503}
 def route(r):
  q=r.request
  if q.url.endswith('/admin'):return r.fulfill(content_type='text/html',body=(root/'admin.html').read_text())
  if q.method=='POST':posts.append(q.url)
  if '/v1/videos/' in q.url:
   ident=q.url.rsplit('/',1)[-1];value=states[ident]
   if isinstance(value,int):return r.fulfill(status=value,body='{}')
   return r.fulfill(content_type='application/json',body=json.dumps({'id':ident,**value}))
  return r.fulfill(content_type='application/json',body=json.dumps({'accounts':[],'tasks':[],'stats':{}}))
 page.route('**/*',route);page.goto('http://127.0.0.1:18610/admin')
 page.evaluate('''()=>{videoBatch={storageKey:'fixture',fingerprint:'fixture',imageSuffix:'',rows:['done','bad','queued','missing','offline'].map((id,i)=>({number:i+1,taskId:id,status:'processing',selected:true,prompt:'fixture',imageName:'fixture.jpg'}))};}''')
 page.evaluate('syncVideoBatchStatus(true)')
 rows=page.evaluate('videoBatch.rows')
 assert [x['status'] for x in rows]==['completed','failed','queued','unknown','processing'],rows
 assert not rows[0]['selected'] and rows[1]['error']=='server failure'
 assert rows[3]['taskId']=='missing' and rows[4]['error'].startswith('Chưa đồng bộ')
 assert page.evaluate('JSON.parse(localStorage.fixture).rows[0].status')=='completed'
 states['queued']={'status':'completed'};page.evaluate('syncVideoBatchStatus()')
 assert page.evaluate('videoBatch.rows[2].status')=='completed'
 page.evaluate("allTasks=[{id:'new',status:'completed',created_at:999},{id:'old',status:'processing',created_at:1}]")
 assert page.evaluate('getFilteredTasks().list[0].id')=='old'
 assert not posts,posts
 assert not errors,errors
 b.close()
# Old active tasks must survive the recent-history cap.
sys.path.insert(0,str(root))
with tempfile.TemporaryDirectory() as home:
 os.environ.update(MUSE2API_HOME=home,MUSE2API_PROFILE_ROOT=home,MUSE2API_KEY='offline')
 import app
 app.store.tasks={str(i):{'id':str(i),'status':'completed','created_at':i} for i in range(205)}
 app.store.tasks['old']={'id':'old','status':'processing','created_at':-1}
 assert len(app.store.list_tasks(200))==200
 values=app.admin_tasks(limit=200)['tasks']
 assert len(values)==201 and any(t['id']=='old' for t in values)
print('PASS: stale processing reconciled, server failures/queue/404/network distinguished, no generation, old active task retained and pinned')
