"""Keep virtualized chat scrolled; avoid per-node computed styles/redundant scrolling."""
import sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import MuseEngine
with sync_playwright() as p:
 b=p.chromium.launch(headless=True);page=b.new_page(viewport={'width':1440,'height':2400})
 page.set_content('<style>body{margin:0}#chat{height:400px;overflow:auto}#messages>div{height:25px}</style><div id="chat"><div id="messages">'+('<div>message</div>'*1200)+'</div><textarea></textarea></div>')
 page.evaluate('''()=>{window.styleReads=0;window.scrollCalls=0;const read=window.getComputedStyle;window.getComputedStyle=(...args)=>{styleReads++;return read(...args)};const scroll=Element.prototype.scrollIntoView;Element.prototype.scrollIntoView=function(...args){scrollCalls++;return scroll.apply(this,args)};}''')
 page.evaluate(MuseEngine._SCROLL_BOTTOM_JS)
 assert page.evaluate('chat.scrollHeight-chat.clientHeight-chat.scrollTop<=1')
 first=page.evaluate('({styles:styleReads,scrolls:scrollCalls,nodes:document.querySelectorAll("*").length})')
 assert first['styles']<first['nodes']/10,first
 page.evaluate(MuseEngine._SCROLL_BOTTOM_JS)
 assert page.evaluate('scrollCalls')==first['scrolls']
 page.evaluate('''()=>{const d=document.createElement('div');d.style.height='100px';messages.append(d);}''')
 page.evaluate(MuseEngine._SCROLL_BOTTOM_JS)
 assert page.evaluate('chat.scrollHeight-chat.clientHeight-chat.scrollTop<=1')
 # No stale scroll-container cache after route/list replacement.
 page.evaluate('''()=>{const old=document.querySelector('#chat');const next=old.cloneNode(true);old.replaceWith(next);}''')
 page.evaluate(MuseEngine._SCROLL_BOTTOM_JS)
 assert page.evaluate('document.querySelector("#chat").scrollHeight-document.querySelector("#chat").clientHeight-document.querySelector("#chat").scrollTop<=1')
 b.close()
print('PASS: bottom reached, new messages/container replacement detected, redundant scroll avoided; style reads',first['styles'],'for',first['nodes'],'nodes')
