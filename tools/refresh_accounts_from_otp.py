"""Authorized native email-OTP login. Read supplier records from stdin; never print credentials.

Uses Muse's published browser login flow (restart -> send-otp -> confirm-otp).
Does not create accounts, accept terms, solve challenges, or generate media.
"""
import argparse,hashlib,json,os,re,sys,time
from pathlib import Path
from urllib.parse import urlsplit,urlunsplit
import requests

BASE='https://muse.ai'
HEADERS={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36','Origin':BASE,'Referer':BASE+'/','Sec-Fetch-Site':'same-origin','Sec-Fetch-Mode':'cors','Sec-Fetch-Dest':'empty'}
class LoginStopped(Exception):pass

def native(session, route, payload):
    response=session.post(BASE+'/api/auth/native/'+route,json=payload,timeout=30,allow_redirects=False)
    try:body=response.json()
    except ValueError:raise LoginStopped(f'{route}: HTTP {response.status_code}, không nhận được phản hồi đăng nhập hợp lệ')
    if response.status_code not in (200,201):
        kind=body.get('type') or body.get('error') or 'request_failed'
        kind=kind if isinstance(kind,str) and re.fullmatch('[A-Za-z_ -]{1,70}',kind) else 'request_failed'
        raise LoginStopped(f'{route}: HTTP {response.status_code} ({kind})')
    return body

def mailbox(record):
    if record.get('provider')=='tempmail_plus':
        from tools.tempmail_plus import TempMailPlusInbox,InboxNeedsAttention
        try:
            if '_inbox' not in record:record['_inbox']=TempMailPlusInbox(record['email'])
            return record['_inbox'].poll()
        except InboxNeedsAttention as exc:raise LoginStopped(str(exc)) from None
    url=record['otp_url'].replace('\\:',':').replace('\\/','/')
    u=urlsplit(url)
    if u.scheme!='https' or u.hostname!='otp.haiproxy.top':raise LoginStopped('Link OTP không thuộc dịch vụ đã được chỉ định')
    endpoint=urlunsplit((u.scheme,u.netloc,'/otp',u.query,''))
    r=requests.get(endpoint,timeout=20);r.raise_for_status();return r.json()

def recover_workspace(session):
    """Use the standard recovery request published by Muse's UI; stop at checkpoints."""
    response=session.post(BASE+'/api/hatch/lease-vm',json={'vmType':'standard'},timeout=30,allow_redirects=False)
    try:body=response.json()
    except ValueError:return 'unavailable'
    if response.status_code==403 and body.get('checkpoint_url'):
        return 'checkpoint_required'
    if response.status_code==200 and body.get('status')=='assigned':
        return 'assigned'
    return 'unavailable'

def login(record):
    try:return _login(record)
    finally:
        inbox=record.pop('_inbox',None)
        if inbox is not None:inbox.close()


def _login(record):
    session=requests.Session();session.headers.update(HEADERS)
    session.get(BASE+'/',timeout=30).raise_for_status()
    state=native(session,'restart',{'resume':False})
    if state.get('flow_state')!='started' or not state.get('csrf_token'):raise LoginStopped('Chưa khởi tạo được phiên đăng nhập')
    session.headers['X-Hatch-CSRF-Token']=state['csrf_token']
    try:previous=str(mailbox(record).get('otp') or '')
    except (requests.RequestException,ValueError):previous=''
    state=native(session,'send-otp',{'contact_point':record['email'],'region':'US'})
    status=state.get('registration_state')
    print(record['label']+': đã gửi yêu cầu OTP; bước '+str(status),flush=True)
    if status not in ('otp_sent','login_otp_sent','code_sent',None):
        raise LoginStopped('Cần bước đăng nhập bổ sung: '+str(status))
    deadline=time.monotonic()+180;code='';last_progress=time.monotonic()
    while time.monotonic()<deadline:
        try:
            message=mailbox(record);candidate=str(message.get('otp') or '').strip()
            if re.fullmatch(r'\d{6}',candidate) and candidate!=previous:code=candidate;break
        except (requests.RequestException,ValueError):pass
        if time.monotonic()-last_progress>=25:print(record['label']+': đang chờ OTP mới',flush=True);last_progress=time.monotonic()
        time.sleep(3)
    if not code:raise LoginStopped('Hết thời gian chờ OTP mới; không dùng lại mã cũ')
    state=native(session,'confirm-otp',{'otp_code':code,'remember_device':True,'return_to':'/'})
    code=''
    status=state.get('registration_state')
    print(record['label']+': xác thực OTP; bước '+str(status),flush=True)
    if status in ('completion_required','ntp_upsell','password_required','two_factor_required','reactivation_required'):
        raise LoginStopped('Đăng nhập yêu cầu bước bổ sung: '+str(status))
    cookies={c.name:c.value for c in session.cookies if c.value}
    if not cookies.get('hatch_sess'):raise LoginStopped('Đã nhập OTP nhưng chưa nhận được phiên Muse; không thay cookie cũ')
    journal=Path('/app/data/login-sessions');journal.mkdir(mode=0o700,exist_ok=True)
    saved=journal/(hashlib.sha256(record['label'].encode()).hexdigest()[:24]+'.json');saved.write_text(json.dumps({'cookies':cookies,'expires':{c.name:int(c.expires) for c in session.cookies if c.expires and c.expires>0}}));saved.chmod(0o600)
    verify=session.get(BASE+'/api/session',timeout=30,allow_redirects=False)
    if verify.status_code!=200:raise LoginStopped('Cookie sau đăng nhập chưa hợp lệ: HTTP '+str(verify.status_code))
    try:status=verify.json().get('status')
    except ValueError:raise LoginStopped('Không xác nhận được phiên Muse')
    if status not in ('assigned','unavailable'):raise LoginStopped('Trạng thái phiên chưa xác định: '+str(status))
    if status=='unavailable':status=recover_workspace(session)
    print(record['label']+': phiên được xác thực; workspace '+str(status),flush=True)
    # Carry only login cookies; drop transient state/CSRF values using the shared importer.
    from store import clean_auth_cookies
    expires={c.name:int(c.expires) for c in session.cookies if c.expires and c.expires>0}
    cookies,expires=clean_auth_cookies({c.name:c.value for c in session.cookies},expires)
    return cookies,expires,status

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--first',action='store_true');args=parser.parse_args()
    records=json.load(sys.stdin);records=records[:1] if args.first else records
    api=requests.Session();key=os.environ.get('MUSE2API_KEY','');api.headers.update({'Authorization':'Bearer '+key})
    response=api.get('http://127.0.0.1:18610/admin/accounts',timeout=15);response.raise_for_status();accounts=response.json()['accounts']
    results=[]
    for record in records:
        target=next((a for a in accounts if a.get('label')==record['label']),None)
        if not target:results.append({'label':record['label'],'ok':False,'reason':'Không tìm thấy tài khoản cũ'});continue
        try:
            cookies,expires,workspace=login(record)
            response=api.post('http://127.0.0.1:18610/admin/accounts/'+target['id']+'/cookies',json={'cookies':cookies,'expires':expires},timeout=20);response.raise_for_status()
            results.append({'label':record['label'],'ok':True,'id':target['id'],'workspace':workspace});print(record['label']+': đã cập nhật cookie hợp lệ',flush=True)
        except LoginStopped as exc:
            results.append({'label':record['label'],'ok':False,'reason':str(exc)});print(record['label']+': '+str(exc),flush=True)
        except requests.RequestException as exc:
            results.append({'label':record['label'],'ok':False,'reason':type(exc).__name__});print(record['label']+': lỗi kết nối '+type(exc).__name__,flush=True)
        report=Path('/app/data/diagnostics/otp-login-report.json');report.write_text(json.dumps(results,ensure_ascii=False,indent=2));report.chmod(0o600)
    print('Kết quả:',sum(r['ok'] for r in results),'/',len(results),flush=True)
if __name__=='__main__':main()


def parse_records(text):
    from urllib.parse import parse_qs
    if not isinstance(text,str) or len(text.encode())>2*1024*1024:
        raise ValueError('File tối đa 2 MiB')
    records=[];seen=set()
    for number,line in enumerate(text.lstrip('\ufeff').splitlines(),1):
        if not line.strip() or line.lstrip().startswith('#'):continue
        fields=[x.strip() for x in line.rstrip().removesuffix('\\').rstrip().split('|')]
        if len(fields) in (2,3) and re.fullmatch(r'[^\s@|=]+@[^\s@|=]+\.[^\s@|=]+',fields[0]):
            email,url=fields[0],fields[-1]
            u=urlsplit(url.replace('\\:',':').replace('\\/','/'))
            domains={'mailto.plus','fexpost.com','fexbox.org','mailbox.in.ua','rover.info','fextemp.com','any.pink','merepost.com'}
            if u.scheme!='https' or u.netloc!='tempmail.plus' or email.rsplit('@',1)[1].lower() not in domains:
                raise ValueError(f'Dòng {number}: hộp thư chưa được hỗ trợ; cần trang TempMail.Plus hợp lệ')
            label='Muse-'+hashlib.sha256(email.lower().encode()).hexdigest()[:10]
            if label in seen:raise ValueError(f'Dòng {number}: tài khoản trùng trong file')
            seen.add(label);records.append(dict(label=label,email=email,otp_url='https://tempmail.plus/en/',provider='tempmail_plus',create_if_missing=True));continue
        if fields and re.fullmatch(r'[^\s@|=]+@[^\s@|=]+\.[^\s@|=]+',fields[0]):
            raise ValueError('File định dạng mới đã có cookie: dùng nút Import account để nhập. Đăng nhập OTP tự động chưa hỗ trợ loại file này.')
        if len(fields)!=4:raise ValueError(f'Dòng {number}: cần Mã | email | link OTP | cookie')
        label,email,url,_=fields
        url=url.replace('\\:',':').replace('\\/','/')
        u=urlsplit(url);q=parse_qs(u.query)
        if (not label or len(label)>80 or label in seen or '@' not in email or
            u.scheme!='https' or u.netloc!='otp.haiproxy.top' or
            q.get('email')!=[email] or not q.get('key')):
            raise ValueError(f'Dòng {number}: mã/email/link OTP không hợp lệ hoặc trùng mã')
        seen.add(label);records.append(dict(label=label,email=email,otp_url=url))
    if not records or len(records)>100:raise ValueError('Cần từ 1 đến 100 tài khoản')
    return records
