"""Hourly quota replies must disable/fail over, not be mistaken for generic refusals."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import MuseEngine
positive=[
 'Video này chưa tạo được vì đã chạm giới hạn tạo video trong 7 ngày, nên hiện chưa có file MP4 để gửi.',
 'Cảnh chưa tạo được vì đã chạm giới hạn tạo video của 7 ngày gần nhất.',
 'You have reached your weekly video limit.',
 'Weekly video limit reached.',

 'Video chưa tạo được vì đã chạm giới hạn tạo video trong giờ này, nên chưa có file MP4 để gửi.',
 'Lần này chưa tạo được video — hệ thống tạo video đã chạm giới hạn theo giờ, nên chưa có file MP4.',
 'Lần tạo này bị chặn bởi giới hạn video theo giờ nên chưa có MP4.',
 'Lần tạo này bị chặn vì hệ thống đã chạm giới hạn video theo giờ, nên chưa có MP4.',
]
for text in positive:
 assert MuseEngine._media_quota_exhausted(text),text
 assert not MuseEngine._media_status_pending(text)
for text in ['Video chưa tạo được vì hệ thống đang quá tải.', 'Video bị chặn ở bước kiểm tra an toàn.', 'Video đã hoàn thành; giới hạn video theo giờ vẫn chưa đạt.', 'Giới hạn video tuần đã khôi phục; video đã hoàn thành.', 'Tài khoản chưa chạm giới hạn video trong 7 ngày.']:
 assert not MuseEngine._media_quota_exhausted(text),text
print('PASS: actual hourly quota replies detected; overload, safety rejection and healthy replies excluded')

# The first limit is terminal even when the local budget still has all 12 slots.
import test_generation_queue as fixture
case=fixture.GenerationQueueTests();case.setUp();app=fixture.app
try:
 aid=case.accounts[0]['id'];app.store.update_account(aid,video_completed_total=0)
 exc=app._record_generation_failure(app.store.get_account(aid),app.MuseGenerationError(positive[0]),kind='video')
 assert isinstance(exc,app.MuseQuotaExhaustedError)
 account=app.store.get_account(aid)
 assert not account['enabled'] and account['video_quota_blocked'] and account['video_completed_total']==0
 app.store.touch_keepalive(aid,True,'healthy session')
 app.store.clear_video_cooldown(aid)
 assert not app.store.get_account(aid)['enabled']
 print('PASS: first limit disables with 0 videos used; keepalive/clearing cooldown do not re-enable')
finally:case.tearDown();case.doCleanups()
