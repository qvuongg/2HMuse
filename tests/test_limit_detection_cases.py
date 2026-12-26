"""Explicit weekly limits vs transient failures; no live account requests."""
import sys,unicodedata,os,tempfile,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import MuseEngine
positive=[
 'Video này chưa tạo được vì đã chạm giới hạn tạo video trong 7 ngày, nên hiện chưa có file MP4 để gửi.',
 'Cảnh chưa tạo được vì đã chạm giới hạn tạo video của 7 ngày gần nhất.',
 'Bạn đã sử dụng hết lượt tạo video trong tuần.',
 'Hạn mức tạo video của tuần này đã cạn.',
 'Không còn lượt tạo video trong 7 ngày.',
 'Weekly video generation limit has been reached.',
 "You've hit your video generation limit for this week.",
 'The video generation quota is exhausted.',
 'VIDEO_WEEKLY_LIMIT_REACHED','VIDEO_QUOTA_EXCEEDED','WEEKLY_VIDEO_QUOTA_EXHAUSTED',
 'Dein wöchentliches Videolimit wurde erreicht.',
 'Das Videokontingent ist ausgeschöpft.',
 'Týdenní limit pro videa byl dosažen.',
 'Limit pro generování videí byl vyčerpán.',
 'Dosáhli jste týdenního limitu.',
 '近7天视频生成次数已达上限。',
]
negative=[
 'HTTP 429 Too Many Requests; retry later.', 'HTTP 503 service unavailable.',
 'Video generation is temporarily overloaded.', 'Video blocked by safety checks.',
 'Video chưa tạo được vì hệ thống đang quá tải.',
 'Tài khoản chưa chạm giới hạn video trong 7 ngày.',
 'Giới hạn video tuần đã khôi phục; video đã hoàn thành.',
 'Weekly video quota has not been reached.',
 'Das Videolimit wurde noch nicht erreicht.',
 'Týdenní limit nebyl dosažen.',
]
for value in positive:
 assert MuseEngine._media_quota_exhausted(value),value
 assert MuseEngine._media_quota_exhausted(unicodedata.normalize('NFD',value)),value
for value in negative:assert not MuseEngine._media_quota_exhausted(value),value
print('PASS:',len(positive),'limit cases and accent normalization;',len(negative),'transient/negative/recovered cases excluded')
# A sibling can hit quota while this task is uploading; do not send its prompt.
import test_generation_queue as fixture
from unittest.mock import patch
case=fixture.GenerationQueueTests();case.setUp();app=fixture.app
try:
 blocked=case.accounts[1]['id'];sent=[]
 app.store.video_routing={'preferred':blocked,'groups':{}}
 def generate(cookies,prompt,**kw):
  if cookies['hatch_sess']=='b':app.store.mark_video_cooldown(blocked,positive[0],mode='quota')
  kw['before_send']()
  sent.append(cookies['hatch_sess']);return {'filename':'fixture.mp4'}
 with patch.object(app.engine,'generate',side_effect=generate):
  result=app._run_generation('fixture','video',600,video_group='quota-guard')
  app._run_generation('next','video',600,video_group='quota-guard')
 assert 'b' not in sent and not app.store.get_account(blocked)['enabled']
 # A failed first attempt followed by another account's success stays attributable.
 a,b=case.accounts[0]['id'],case.accounts[2]['id']
 now=1800000000
 app.store.tasks={'mixed':{'id':'mixed','kind':'video','status':'completed','account':b,'created_at':now,'attempt_history':[{'account':a,'started_at':now,'ended_at':now+1,'error':positive[0]},{'account':b,'started_at':now+2}]}}
 Path(app.store.cfg.tasks_file).write_text(json.dumps(app.store.tasks))
 from store import Store
 restored=Store(app.store.cfg)
 assert not restored.get_account(a)['enabled'] and restored.get_account(b)['enabled']
 print('PASS: pre-send guard prevents submission after sibling limit; next tasks avoid account; restart attributes attempt errors correctly')
finally:case.tearDown();case.doCleanups()
