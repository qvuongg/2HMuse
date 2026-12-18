"""Offline parallel-group scheduling; no real account or network generation."""
import concurrent.futures
import threading
import time
from unittest.mock import patch
import unittest
import test_generation_queue as fixture

app = fixture.app


class VideoGroups(fixture.GenerationQueueTests):
    def setUp(self):
        super().setUp()
        app.store.video_routing={'groups':{}}
        app.store.video_counts={}
        patcher=patch.object(app,'GEN_LOCK',app.ConcurrencyLock(6));patcher.start();self.addCleanup(patcher.stop)

    def test_two_batches_of_six_stay_on_one_account_until_twelve_then_rotate(self):
        app.store.video_routing['preferred']=self.accounts[1]['id']
        barrier=threading.Barrier(6)
        lock=threading.Lock();calls=[];active=[0];peak=[0]
        def generate(cookies,prompt,**kwargs):
            with lock:
                active[0]+=1;peak[0]=max(peak[0],active[0]);calls.append((cookies['hatch_sess'],prompt))
            barrier.wait(timeout=5)
            with lock:active[0]-=1
            return {'filename':prompt+'.mp4'}
        with patch.object(app.engine,'generate',side_effect=generate):
            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
                results=[]
                for start in (0,6):
                    futures=[pool.submit(app._run_generation,f'prompt{i}','video',600,video_group='batch:0') for i in range(start,start+6)]
                    results.extend(f.result(timeout=10) for f in futures)
        self.assertEqual(peak[0],6)
        self.assertEqual({a for a,_ in calls},{'b'})
        self.assertEqual({r[0]['filename'] for r in results},{f'prompt{i}.mp4' for i in range(12)})
        self.assertFalse(app.ACCOUNT_POOL.busy_accounts)
        self.assertFalse(app.ACCOUNT_POOL.video_counts)
        next_acc=app.ACCOUNT_POOL.acquire(kind='video',video_group='batch:1',timeout=1)
        self.assertNotEqual(next_acc['id'],self.accounts[1]['id'])
        app.ACCOUNT_POOL.release(next_acc['id'])

    def test_group_does_not_spill_when_six_slots_are_busy(self):
        app.store.video_routing['preferred']=self.accounts[1]['id']
        aids=[app.ACCOUNT_POOL.acquire(kind='video',video_group='full:0',timeout=1)['id'] for _ in range(6)]
        self.assertEqual(set(aids),{self.accounts[1]['id']})
        with self.assertRaises(app.MuseGenerationError):
            app.ACCOUNT_POOL.acquire(kind='video',video_group='full:0',timeout=.03)
        with self.assertRaises(app.MuseGenerationError):
            app.ACCOUNT_POOL.acquire(account_id=aids[0],timeout=.03)
        for aid in aids:app.ACCOUNT_POOL.release(aid)
        self.assertFalse(app.ACCOUNT_POOL.busy_accounts)

    def test_limit_block_survives_late_success_keepalive_elapsed_cooldown_and_restart(self):
        aid=self.accounts[1]['id']
        app.store.mark_video_cooldown(aid,'video_daily_budget_exhausted',mode='quota')
        app.store.update_account(aid,video_cooldown_until=0)
        app.store.record_video_success(aid)  # An already running sibling completes late.
        app.store.touch_keepalive(aid,True,'session healthy')
        self.assertTrue(app.store.is_video_cooling(app.store.get_account(aid)))
        self.assertNotEqual(app.store.pick_account(kind='video')['id'],aid)
        reloaded=app.Store(app.CFG)
        self.assertTrue(reloaded.get_account(aid)['video_quota_blocked'])
        self.assertNotEqual(reloaded.pick_account(kind='video')['id'],aid)
        self.assertFalse(reloaded.get_account(aid)['enabled'])
        self.assertIsNone(reloaded.pick_account(kind='image',exclude_ids={self.accounts[0]['id'],self.accounts[2]['id']}))
        reloaded.clear_video_cooldown(aid)
        self.assertFalse(reloaded.is_video_cooling(reloaded.get_account(aid)))
        self.assertFalse(reloaded.get_account(aid)['enabled'])

    def test_numbered_media_labels_validate_prompt_and_keep_files_unique(self):
        from pathlib import Path
        task=app.store.create_task('video','prompt for video 2')
        Path(app.CFG.media_dir).mkdir(parents=True,exist_ok=True)
        Path(app.CFG.media_dir,'unique-test.mp4').write_bytes(b'test-video')
        app.store.update_task(task['id'],status='completed',result={'filename':'unique-test.mp4'})
        req=app.VideoBatchLabels(items=[app.VideoBatchLabel(task_id=task['id'],prompt='wrong prompt',output_name='9a.mp4')])
        self.assertEqual(app.label_video_batch(req)['updated'],0)
        req.items[0].prompt='prompt for video 2';req.items[0].output_name='2a.mp4'
        self.assertEqual(app.label_video_batch(req)['updated'],1)
        media=next(x for x in app.admin_media()['media'] if x['name']=='unique-test.mp4')
        self.assertEqual(media['output_name'],'2a.mp4')
        self.assertEqual(media['name'],'unique-test.mp4')
        response=app.get_video_content(task['id'])
        self.assertIn('2a.mp4',response.headers['content-disposition'])

    def test_twelfth_success_disables_account_and_reset_keeps_disabled(self):
        aid=self.accounts[1]['id'];app.store.update_account(aid,video_completed_total=11)
        lease=app.ACCOUNT_POOL.acquire(kind='video',video_group='last-slot:0',timeout=1)
        # Bind this group explicitly to the account with only one slot left.
        app.ACCOUNT_POOL.release(lease['id'])
        app.store.video_routing['groups']['last-slot:0']={'account':aid}
        lease=app.ACCOUNT_POOL.acquire(kind='video',video_group='last-slot:0',timeout=1)
        self.assertEqual(lease['id'],aid)
        with self.assertRaises(app.MuseGenerationError):
            app.ACCOUNT_POOL.acquire(kind='video',video_group='last-slot:0',timeout=.03)
        app.store.record_video_success(aid);app.ACCOUNT_POOL.release(aid)
        self.assertFalse(app.store.get_account(aid)['enabled'])
        self.assertEqual(app.store.video_budget_remaining(app.store.get_account(aid)),0)
        reloaded=app.Store(app.CFG);self.assertFalse(reloaded.get_account(aid)['enabled'])
        reloaded.clear_video_cooldown(aid)
        self.assertFalse(reloaded.get_account(aid)['enabled'])
        self.assertEqual(reloaded.video_budget_remaining(reloaded.get_account(aid)),12)

    def test_verified_recovery_reuses_file_without_generation_or_quota(self):
        import asyncio
        from pathlib import Path
        task=app.store.create_task('video','recovered exact prompt')
        Path(app.CFG.media_dir).mkdir(parents=True,exist_ok=True)
        Path(app.CFG.media_dir,'recovered-test.mp4').write_bytes(b'existing-video')
        app.store.update_task(task['id'],status='completed',verified_reuse=True,output_name='4.mp4',result={'filename':'recovered-test.mp4'})
        for account in self.accounts:app.store.update_account(account['id'],enabled=False)
        count=len(app.store.tasks)
        with patch.object(app.engine,'generate') as generate, patch.object(app,'_prepare_reference_images') as prepare:
            result=asyncio.run(app.create_video(app.VideoRequest(prompt='recovered exact prompt',output_name='4.mp4',video_group='old-batch:0')))
        self.assertEqual(result['id'],task['id']);self.assertTrue(result['reused_existing'])
        self.assertEqual(len(app.store.tasks),count);generate.assert_not_called();prepare.assert_not_called()
        self.assertIsNone(app._verified_existing_video('different prompt','4.mp4'))
        self.assertIsNone(app._verified_existing_video('recovered exact prompt','5.mp4'))

    def test_quota_hidden_in_timeout_disables_account(self):
        aid=self.accounts[1]['id']
        text='等待生成超时。最后回复: 视频额度已达近 7 天上限，无法继续生成'
        error=app._record_generation_failure(self.accounts[1],app.MuseGenerationError(text),'video')
        self.assertIsInstance(error,app.MuseQuotaExhaustedError)
        self.assertFalse(app.store.get_account(aid)['enabled'])

    def test_migration_ignores_old_quota_only_after_a_new_successful_submission(self):
        recovered, late = self.accounts[0]['id'], self.accounts[1]['id']
        app.store.tasks = {
            'oldquota': {'kind':'video','status':'failed','account':recovered,'created_at':10,'updated_at':20,'error':'quota exhausted'},
            'newsuccess': {'kind':'video','status':'completed','account':recovered,'created_at':21,'updated_at':30},
            'quota': {'kind':'video','status':'failed','account':late,'created_at':10,'updated_at':20,'error':'quota exhausted'},
            'sibling': {'kind':'video','status':'completed','account':late,'created_at':11,'updated_at':30},
        }
        app.store._seed_video_quota_blocks()
        self.assertFalse(app.store.get_account(recovered).get('video_quota_blocked'))
        self.assertTrue(app.store.get_account(late).get('video_quota_blocked'))

    def test_group_limit_failover_persists_for_following_tasks(self):
        app.store.video_routing['preferred']=self.accounts[1]['id']
        aid=self.accounts[1]['id'];calls=[]
        def generate(cookies,prompt,**kwargs):
            calls.append(cookies['hatch_sess'])
            if cookies['hatch_sess']=='b':raise app.MuseQuotaExhaustedError('video_daily_budget_exhausted')
            return {'filename':prompt+'.mp4'}
        with patch.object(app.engine,'generate',side_effect=generate):
            first=app._run_generation('one','video',600,video_group='limit:0')
            second=app._run_generation('two','video',600,video_group='limit:0')
        self.assertEqual(calls.count('b'),1)
        self.assertEqual(first[1],second[1])
        self.assertTrue(app.store.get_account(aid)['video_quota_blocked'])


if __name__=='__main__':unittest.main(verbosity=2)
