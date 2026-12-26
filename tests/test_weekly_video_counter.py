"""Seven-day tool counter resets without re-enabling Disabled accounts."""
import sys,os,tempfile,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from config import Config
from store import Store
start=1900000000;week=7*86400
with tempfile.TemporaryDirectory() as home:
 os.environ.update(MUSE2API_HOME=home,MUSE2API_PROFILE_ROOT=home)
 cfg=Config()
 with patch('store.time.time',return_value=start):
  st=Store(cfg);a=st.add_account({'hatch_sess':'fixture'},'fixture');aid=a['id']
  st.update_account(aid,video_completed_total=11,enabled=False,video_quota_blocked=True)
 with patch('store.time.time',return_value=start+week-1):assert st.list_accounts()[0]['video_completed_total']==11
 with patch('store.time.time',return_value=start+week):
  row=st.list_accounts()[0]
  assert row['video_completed_total']==0 and row['video_budget_remaining']==12
  assert not row['enabled'] and row['video_quota_blocked']
  assert row['video_cycle_resets_at']==start+2*week
  again=Store(cfg);assert again.list_accounts()[0]['video_completed_total']==0
 with patch('store.time.time',return_value=start+3*week+50):
  st.record_video_success(aid);row=st.list_accounts()[0]
  assert row['video_completed_total']==1 and row['video_cycle_resets_at']==start+4*week
  assert not row['enabled'] and row['video_quota_blocked']
 # Legacy imports retain existing counts and begin their cycle at migration time.
 values=json.loads(Path(cfg.accounts_file).read_text());values[0].pop('video_period_started_at');values[0]['video_completed_total']=7;Path(cfg.accounts_file).write_text(json.dumps(values))
 with patch('store.time.time',return_value=start+5*week):
  legacy=Store(cfg);row=legacy.list_accounts()[0]
  assert row['video_completed_total']==7 and row['video_cycle_resets_at']==start+6*week
print('PASS: boundary, persistence, missed periods, first success after expiry, legacy count retained, Disabled/quota blocks unchanged')
