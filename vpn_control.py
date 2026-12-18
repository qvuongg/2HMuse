"""Manage the prepared Surfshark-only network without printing credentials."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
SECRET = Path(os.environ.get('MUSE2API_SURFSHARK_ENV', str(Path.home()/'.config/muse2api/surfshark.env')))
COMPOSE = ['docker','compose','-f',str(ROOT/'docker-compose.yml'),'-f',str(ROOT/'docker-compose.vpn.yml')]


def credentials_ready():
    if not SECRET.exists():
        return False
    values = {}
    for line in SECRET.read_text().splitlines():
        if '=' in line and not line.lstrip().startswith('#'):
            k,v=line.split('=',1);values[k.strip()]=v.strip().strip('"\'')
    return bool(values.get('OPENVPN_USER') and values.get('OPENVPN_PASSWORD'))


def active_tasks():
    # Read only; never expose the inspected container environment.
    raw=subprocess.check_output(['docker','inspect','muse2api'],stderr=subprocess.DEVNULL)
    container=json.loads(raw)[0]
    path=ROOT/'data/tasks.json'
    records=json.loads(path.read_text()) if path.exists() else []
    if container['State']['Running']:
        env=dict(x.split('=',1) for x in container['Config']['Env'] if '=' in x)
        req=urllib.request.Request('http://127.0.0.1:18610/admin/status',headers={'Authorization':'Bearer '+env.get('MUSE2API_KEY','')})
        data=json.load(urllib.request.urlopen(req,timeout=8))
        if not path.exists():records=data.get('tasks',[])
    rows=records.values() if isinstance(records,dict) else records
    return any(t.get('status') in ('queued','processing','running','pending') for t in rows)


def run_compose(*args):
    subprocess.run(COMPOSE+list(args),cwd=ROOT,check=True)


def health():
    r=subprocess.run(['docker','inspect','muse2api-vpn','--format','{{.State.Health.Status}}'],capture_output=True,text=True)
    return r.stdout.strip() if r.returncode==0 else 'not-started'


def docker_ip(container):
    for url in ('https://ipinfo.io/json','https://www.cloudflare.com/cdn-cgi/trace'):
        if container=='muse2api-vpn':
            cmd=['docker','exec',container,'wget','-qO-','-T','12',url]
        else:
            cmd=['docker','exec',container,'python','-c',
                 "import urllib.request,sys;print(urllib.request.urlopen(sys.argv[1],timeout=12).read().decode())",url]
        try:
            text=subprocess.check_output(cmd,stderr=subprocess.DEVNULL,timeout=20).decode()
            if 'cdn-cgi/trace' in url:
                d=dict(line.split('=',1) for line in text.splitlines() if '=' in line)
                return {'ip':d.get('ip'),'country':d.get('loc')}
            d=json.loads(text)
            if d.get('ip') and d.get('country'):
                return {k:d.get(k) for k in ('ip','country','org')}
        except (OSError,ValueError,subprocess.SubprocessError):
            continue
    raise RuntimeError('Không xác nhận được IP từ các dịch vụ kiểm tra mạng')


def start():
    if not credentials_ready():
        raise SystemExit(f'Chưa có thông tin Manual setup của Surfshark trong {SECRET}. Không đổi mạng hiện tại.')
    os.chmod(SECRET,0o600)
    if active_tasks():
        raise SystemExit('Đang có video/ảnh được xử lý. Dừng gửi tác vụ mới và chờ kết thúc trước khi đổi mạng.')
    run_compose('config','--quiet')
    # Both direct mode and the VPN gateway publish port 18610; release it first.
    run_compose('stop','muse2api')
    run_compose('up','-d','surfshark')
    deadline=time.monotonic()+180
    while time.monotonic()<deadline:
        if health()=='healthy':break
        time.sleep(3)
    else:
        raise SystemExit('VPN chưa kết nối thành công. Muse2API giữ trạng thái dừng để không chạy mạng trực tiếp. Kiểm tra kết nối Surfshark.')
    ip=docker_ip('muse2api-vpn')
    if not ip.get('ip') or ip.get('country')!='US':
        raise SystemExit('VPN chưa xác nhận đầu ra United States. Không chuyển Muse2API: '+json.dumps(ip))
    run_compose('up','-d','muse2api')
    for _ in range(20):
        try:
            urllib.request.urlopen('http://127.0.0.1:18610/healthz',timeout=2)
            break
        except OSError:time.sleep(1)
    try:
        actual=docker_ip('muse2api')
        if actual.get('ip')!=ip['ip'] or actual.get('country')!='US':
            raise RuntimeError('IP khác với cổng VPN đã xác nhận')
    except Exception:
        run_compose('stop','muse2api')
        raise SystemExit('Không xác nhận được IP VPN của Muse2API; đã dừng dịch vụ để không chạy nhầm mạng trực tiếp.')
    print('VPN chung đã bật; IP thực tế của Muse2API:',json.dumps(actual,ensure_ascii=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['check','start','status']);args=p.parse_args()
    if args.action=='check':
        print('Surfshark credentials:', 'đã điền' if credentials_ready() else 'chưa điền')
        subprocess.run(COMPOSE+['config','--quiet'],cwd=ROOT,check=True)
    elif args.action=='status':
        print('VPN health:',health())
        if health()=='healthy':print(json.dumps(docker_ip('muse2api-vpn'),ensure_ascii=False))
    else:start()
