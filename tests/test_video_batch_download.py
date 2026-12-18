"""Offline ZIP regression: python tests/test_video_batch_download.py [app.py]."""
import asyncio
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import zipfile


async def check(source, home):
    os.environ.update(MUSE2API_HOME=home, MUSE2API_PROFILE_ROOT=home,
                      MUSE2API_KEY='test-only', MUSE2API_PUBLIC_BASE='')
    sys.path.insert(0, str(source.parent))
    spec = importlib.util.spec_from_file_location('batch_download_target', source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)

    async def post(ids, authorized=True, suffix=""):
        body = json.dumps({'task_ids': ids, 'filename_suffix': suffix}).encode()
        headers = [(b'content-type', b'application/json')]
        if authorized:
            headers.append((b'authorization', b'Bearer test-only'))
        path = '/v1/video-batch/download'
        scope = {'type': 'http', 'asgi': {'version': '3.0'}, 'http_version': '1.1',
                 'method': 'POST', 'scheme': 'http', 'path': path, 'raw_path': path.encode(),
                 'query_string': b'', 'root_path': '', 'headers': headers,
                 'server': ('test', 80), 'client': ('test', 1)}
        messages = []
        sent = False
        async def receive():
            nonlocal sent
            if not sent:
                sent = True
                return {'type': 'http.request', 'body': body, 'more_body': False}
            await asyncio.Event().wait()
        async def send(message):
            messages.append(message)
        await module.app(scope, receive, send)
        status = next(m['status'] for m in messages if m['type'] == 'http.response.start')
        return status, b''.join(m.get('body', b'') for m in messages)

    ids = []
    for number in range(1, 26):
        name = f'server-video-{number}.mp4'
        Path(module.CFG.media_dir, name).write_bytes(f'video-{number}'.encode())
        task = module.store.create_task('video', f'prompt-{number}')
        module.store.update_task(task['id'], status='completed', result={'filename': name})
        ids.append(task['id'])
    status, body = await post(ids)
    assert status == 200
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        assert z.namelist() == [f'{i}.mp4' for i in range(1, 26)]
        for i in range(1, 26):
            assert z.read(f'{i}.mp4') == f'video-{i}'.encode()
    status, body = await post(ids, suffix='a')
    assert status == 200
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        assert z.namelist() == [f'{i}a.mp4' for i in range(1, 26)]
        assert z.read('25a.mp4') == b'video-25'
    assert (await post(ids, suffix='../bad'))[0] == 422
    assert (await post(ids, False))[0] == 401
    assert (await post(['missing-task']))[0] == 409
    pending = module.store.create_task('video', 'pending')
    assert (await post([pending['id']]))[0] == 409
    image = module.store.create_task('image', 'image')
    module.store.update_task(image['id'], status='completed', result={'filename': 'server-video-1.mp4'})
    assert (await post([image['id']]))[0] == 409
    assert (await post([]))[0] == 422
    assert (await post(ids * 5))[0] == 422
    Path(module.CFG.media_dir, 'server-video-1.mp4').unlink()
    assert (await post(ids))[0] == 404
    print('PASS: ZIP 1..25 exact ordering/content, authentication, unfinished/non-video/missing files, size limits; no generation.')


if __name__ == '__main__':
    source = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'app.py'
    with tempfile.TemporaryDirectory(prefix='muse-batch-test-') as home:
        asyncio.run(check(source, home))
