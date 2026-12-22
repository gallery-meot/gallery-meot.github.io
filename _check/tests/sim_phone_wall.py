import sys,os
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok,errs,B,OUT,ROOT,done,PHONE,PC, launch
from playwright.sync_api import sync_playwright
B=B+'exhibition-simulator/'
IMG=ROOT+'/inroom/guide/img/result.jpg'
with sync_playwright() as p:
    b=launch(p)
    c=b.new_context(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,device_scale_factor=2,locale='ko-KR'); pg=c.new_page()
    pg.on('pageerror',lambda e: errs.append(str(e))); pg.on('console',lambda m: m.type=='error' and 'Failed to load' not in m.text and errs.append(m.text))
    pg.goto(B); pg.evaluate('localStorage.clear()'); pg.reload(); pg.wait_for_timeout(1200)
    ok(pg.is_visible('#wallChip'), 'chip visible before art')
    pg.query_selector('input[type=file][accept*=image]').set_input_files(IMG); pg.wait_for_timeout(1500)
    ok(not pg.is_visible('#wallChip'), 'chip hidden after art')
    ok(not pg.is_visible('#addWallBtn'), 'toolbar add hidden')
    tb=pg.locator('.center>.toolbar').first; ok(pg.evaluate("t=>t.scrollWidth<=t.clientWidth+1", tb.element_handle()), 'toolbar fits without scroll')
    pg.screenshot(path=OUT+'/m2_after.png')
    pg.mouse.click(60,420); pg.wait_for_timeout(300)
    pg.click('#mtabs [data-mt=insp]'); pg.wait_for_timeout(500)
    ok(pg.is_visible('#wAddBtn'), 'add wall in sheet')
    pg.screenshot(path=OUT+'/m2_sheet.png')
    pg.fill('#wW','400'); pg.locator('#wW').evaluate('e=>e.blur()'); pg.wait_for_timeout(400)
    ok(pg.evaluate('S.walls[0].width')==400, 'width change via sheet %s'%pg.evaluate('S.walls[0].width'))
    n0=pg.evaluate("document.querySelectorAll('#wallTabs button,#wallTabs [data-w]').length")
    pg.click('#wAddBtn'); pg.wait_for_timeout(500)
    ok(pg.is_visible('#wallChip'), 'new empty wall shows chip')
    pg.screenshot(path=OUT+'/m2_newwall.png')
    # PC unchanged
    c2=b.new_context(viewport={'width':1280,'height':800}); q=c2.new_page(); q.on('pageerror',lambda e: errs.append('pc '+str(e)))
    q.goto(B); q.evaluate('localStorage.clear()'); q.reload(); q.wait_for_timeout(1200)
    q.query_selector('input[type=file][accept*=image]').set_input_files(IMG); q.wait_for_timeout(1500)
    ok(q.is_visible('#wallChip'), 'PC chip visible')
    ok(q.query_selector('#addWallBtn') is not None, 'PC add-wall button exists (12/21: inside 더보기)')
    q.mouse.click(400,300); q.wait_for_timeout(300)
    ok(not q.is_visible('#wAddBtn'), 'PC no extra add in inspector')
    b.close()
done()
