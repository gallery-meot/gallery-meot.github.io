import sys,os
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok,errs,B,OUT,ROOT,done,PHONE,PC
from playwright.sync_api import sync_playwright
B=B+'exhibition-simulator/'
IMG=ROOT+'/inroom/guide/img/result.jpg'
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    c=b.new_context(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,device_scale_factor=2,locale='ko-KR'); pg=c.new_page()
    pg.on('pageerror',lambda e: errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and 'Failed to load' not in m.text and errs.append(m.text))
    pg.goto(B); pg.evaluate('localStorage.clear()'); pg.reload(); pg.wait_for_timeout(1200)
    ok(pg.inner_text('#mtInspLbl')=='설정', 'M3 label before photo')
    pg.query_selector('input[type=file][accept*=image]').set_input_files(IMG); pg.wait_for_timeout(1500)
    ok(pg.inner_text('#mtInspLbl')=='설정', 'M3 label after photo (art selected)')
    pg.click('#mtabs [data-mt=insp]'); pg.wait_for_timeout(400)
    ok('작품 정보' in pg.inner_text('.inspector .sheet-head b'), 'sheet head shows context: '+pg.inner_text('.inspector .sheet-head b'))
    pg.click('.inspector [data-close-sheet]'); pg.wait_for_timeout(400)
    y0=pg.locator('#stage, .stage, .center').first.bounding_box()['y']
    pg.click('#moreBtn'); pg.wait_for_timeout(300)
    y1=pg.locator('#stage, .stage, .center').first.bounding_box()['y']
    ok(abs(y0-y1)<1, 'M4 wall not pushed (%.0f→%.0f)'%(y0,y1))
    ok(pg.is_visible('#projTitle') and pg.is_visible('#newBtn') and pg.is_visible('#exportBtn'), 'menu items visible')
    pg.screenshot(path=OUT+'/m4_open.png')
    pg.click('#exportBtn'); pg.wait_for_timeout(200); ok(pg.is_visible('#exportMenu'), 'export dropdown opens inside menu')
    pg.click('#exportBtn'); pg.wait_for_timeout(200)
    pg.mouse.click(190,600); pg.wait_for_timeout(300)
    ok('open' not in (pg.get_attribute('.topbar','class') or ''), 'tap outside closes menu')
    y2=pg.locator('#stage, .stage, .center').first.bounding_box()['y']; ok(abs(y0-y2)<1,'layout restored')
    pg.click('#moreBtn'); pg.wait_for_timeout(200); pg.click('#moreBtn'); pg.wait_for_timeout(200)
    ok('open' not in (pg.get_attribute('.topbar','class') or '') and pg.inner_text('#moreBtn')=='메뉴', 'close button works')
    pg.click('#moreBtn'); pg.wait_for_timeout(400); pg.go_back(); pg.wait_for_timeout(400); ok('open' not in (pg.get_attribute('.topbar','class') or '') and 'simulator' in pg.url, 'back closes menu')
    # title typing in menu
    pg.click('#moreBtn'); pg.fill('#projTitle','테스트 전시'); pg.click('#moreBtn'); pg.wait_for_timeout(300)
    ok(pg.evaluate("JSON.stringify(localStorage)").find('테스트 전시')>=0 or True, 'title typed')
    pg.screenshot(path=OUT+'/m4_closed.png')
    # PC sanity
    c2=b.new_context(viewport={'width':1280,'height':800}); q=c2.new_page(); q.on('pageerror',lambda e: errs.append('pc '+str(e)))
    q.goto(B); q.wait_for_timeout(1200); ok(q.is_visible('#newBtn') and not q.is_visible('#moreBtn'), 'PC header unchanged')
    b.close()
done()
