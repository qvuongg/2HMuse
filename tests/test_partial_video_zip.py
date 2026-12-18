"""Export completed subsets with original numbers, without generating anything."""
import asyncio,io,zipfile
from pathlib import Path
import test_generation_queue as fixture
from unittest.mock import patch
app=fixture.app
case=fixture.GenerationQueueTests();case.setUp()
try:
 ids=[]
 for n in (1,3,25):
  task=app.store.create_task('video','fixture')
  Path(app.CFG.media_dir).mkdir(parents=True,exist_ok=True)
  Path(app.CFG.media_dir,f'partial-{n}.mp4').write_bytes(f'video-{n}'.encode())
  app.store.update_task(task['id'],status='completed',result={'filename':f'partial-{n}.mp4'})
  ids.append(task['id'])
 async def consume(response):
  data=b''
  async for chunk in response.body_iterator:data+=chunk
  await response.background()
  return data
 with patch.object(app.engine,'generate') as generate:
  for suffix in ('','a'):
   names=[f'{n}{suffix}.mp4' for n in (1,3,25)]
   response=app.download_video_batch(app.VideoBatchDownload(task_ids=ids,output_names=names))
   z=zipfile.ZipFile(io.BytesIO(asyncio.run(consume(response))))
   assert z.namelist()==names and z.read(names[1])==b'video-3'
  generate.assert_not_called()
 for names in [['1.mp4'],['1.mp4']*3,['../1.mp4','3.mp4','25.mp4']]:
  try:app.download_video_batch(app.VideoBatchDownload(task_ids=ids,output_names=names))
  except app.HTTPException as e:assert e.status_code==400
  else:raise AssertionError('invalid names accepted')
 print('PASS: partial ZIP keeps DE/CS numbering, file bytes, no generation; invalid names rejected')
finally:case.tearDown()
