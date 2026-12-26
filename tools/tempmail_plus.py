"""Read only user-specified TempMail.Plus inboxes in an isolated headless tab."""
import json,re,time
from urllib.parse import quote,urlencode
from html.parser import HTMLParser

class InboxNeedsAttention(Exception):pass

class TempMailPlusInbox:
    def __init__(self,email):
        from config import Config
        from engine import MuseEngine
        self.email=email;self.seen=None;self.engine=MuseEngine(Config())
        try:
            self.engine.start();self.engine.page=self.engine._open_page();self.page=self.engine.page
            self.page.send('Network.setCookie',{'name':'email','value':quote(email,safe=''),'url':'https://tempmail.plus/','path':'/','secure':True})
            self.page.send('Page.navigate',{'url':'https://tempmail.plus/en/'})
            deadline=time.monotonic()+35
            while time.monotonic()<deadline:
                if self.page.js('document.readyState!=="loading" && window.fex?.email===%s'%json.dumps(email)) is True:break
                time.sleep(.5)
            else:raise InboxNeedsAttention('Hộp thư chưa mở được; kiểm tra kết nối hoặc xác minh trên website')
        except Exception:
            self.close();raise

    def close(self):
        try:self.engine.close_current_page()
        finally:
            if self.engine.browser:self.engine.browser.close()

    def request(self,path):
        assert path.startswith('/api/mails') and not path.startswith('//')
        js='''(async()=>{const r=await fetch(%s,{credentials:'same-origin',signal:AbortSignal.timeout(15000)});
          if(!r.ok)return JSON.stringify({result:false,http:r.status});
          try{return JSON.stringify(await r.json());}catch{return JSON.stringify({result:false,challenge:true});}})()'''%json.dumps(path)
        raw=self.page.js(js,await_promise=True,timeout=20)
        try:result=json.loads(raw)
        except (TypeError,ValueError):raise InboxNeedsAttention('Không đọc được hộp thư; cần kiểm tra/xác minh thủ công') from None
        if not isinstance(result,dict) or not result.get('result'):
            raise InboxNeedsAttention('Hộp thư yêu cầu PIN/xác minh hoặc không truy cập được; không tự thử mật khẩu')
        return result

    @staticmethod
    def code(message):
        def find(text):
            values=set(re.findall(r'(?<!\d)(\d{6})(?!\d)',text or ''))
            return next(iter(values)) if len(values)==1 else ''
        subject=str(message.get('subject') or '')
        if code:=find(subject):return code
        class Text(HTMLParser):
            def __init__(self):super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
            def handle_starttag(self,tag,attrs):
                if tag in ('script','style'):self.skip+=1
            def handle_endtag(self,tag):
                if tag in ('script','style'):self.skip=max(0,self.skip-1)
            def handle_data(self,data):
                if not self.skip:self.parts.append(data)
        parser=Text();parser.feed(str(message.get('html') or ''))
        return find(str(message.get('text') or '')+' '+' '.join(parser.parts))

    def poll(self):
        data=self.request('/api/mails?'+urlencode({'email':self.email,'limit':20}));mails=data.get('mail_list')
        if not isinstance(mails,list):raise InboxNeedsAttention('Danh sách thư không đúng định dạng')
        ids={str(m.get('mail_id')) for m in mails if isinstance(m,dict)}
        if self.seen is None:
            self.seen=ids;self.started_at=time.time();return {'otp':''}
        for message in mails:
            ident=str(message.get('mail_id',''))
            if ident in self.seen or not ident.isdigit():continue
            sender=str(message.get('from_mail') or '')+' '+str(message.get('from_name') or '')
            if not re.search(r'muse|hatch|meta',sender+' '+str(message.get('subject') or ''),re.I):
                self.seen.add(ident);continue
            stamp=message.get('timestamp')
            if isinstance(stamp,(float,int)) and stamp<self.started_at-15:
                self.seen.add(ident);continue
            body=self.request('/api/mails/'+ident+'?'+urlencode({'email':self.email}))
            self.seen.add(ident)
            if code:=self.code(body):return {'otp':code,'message_id':ident}
        return {'otp':''}
