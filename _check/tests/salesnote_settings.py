import sys,os
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok,errs,B,OUT,ROOT,done,PHONE,PC
from playwright.sync_api import sync_playwright
B=B+'salesnote/'
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    for name,kw in [('phone',dict(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,device_scale_factor=2)),('pc',dict(viewport={'width':1280,'height':800}))]:
        c=b.new_context(**kw,accept_downloads=True); pg=c.new_page()
        pg.on('console',lambda m: m.type=='error' and errs.append(m.text)); pg.on('pageerror',lambda e: errs.append(str(e)))
        pg.goto(B); pg.evaluate("localStorage.clear();localStorage.setItem('exhibit-sim-lang','ko');localStorage.setItem('ub_products',JSON.stringify([{id:'p1',name:'엽서 세트',price:15000,stock:10}]));localStorage.setItem('ub_sales',JSON.stringify([{id:'s1',ts:Date.now(),method:'현금',items:[{id:'p1',name:'엽서 세트',price:15000,qty:1}],total:15000}]))"); pg.reload(); pg.wait_for_timeout(300)
        pg.click('header >> text=설정'); ok(pg.is_visible('#setOverlay.on'),name+' sheet opens from header')
        ok(not pg.is_visible('#acctSt') or pg.inner_text('#acctSt')=='', name+' status empty at first')
        pg.fill('#setBank','카카오뱅크'); pg.fill('#setAcct','3333-01-1234567'); pg.fill('#setHolder','홍길동'); pg.wait_for_timeout(800)
        ok(pg.inner_text('#acctSt')=='이 기기에 저장됨', name+' autosave status')
        ok('1234567' in (pg.evaluate("localStorage.getItem('ub_acct')") or ''), name+' stored')
        if name=='phone': pg.screenshot(path=OUT+'/s3_sheet.png')
        pg.evaluate("document.querySelector('#setOverlay .modal').scrollTop=9999"); pg.wait_for_timeout(100)
        if name=='phone': pg.screenshot(path=OUT+'/s3_sheet_bottom.png')
        pg.click('#setOverlay >> text=닫기'); ok(not pg.is_visible('#setOverlay.on'), name+' closes')
        pg.click('#acctFab'); ok('1234567' in pg.inner_text('#acctNum'), name+' acct overlay shows number'); pg.keyboard.press('Escape')
        pg.click('#tabBtn-inv'); ok(pg.is_visible('.set-hint'), name+' inv hint'); 
        if name=='phone': pg.screenshot(path=OUT+'/s3_inv.png')
        pg.click('.set-hint button'); ok(pg.is_visible('#setOverlay.on'), name+' hint opens sheet')
        pg.keyboard.press('Escape'); ok(not pg.is_visible('#setOverlay.on'), name+' escape closes')
        pg.click('#tabBtn-log')
        with pg.expect_download() as d: pg.click('#tab-log >> text=엑셀로 받기')
        ok(d.value.suggested_filename.endswith('.csv'), name+' log excel download '+d.value.suggested_filename)
        if name=='phone': pg.screenshot(path=OUT+'/s3_log.png')
        # backdrop + back button
        pg.click('header >> text=설정'); pg.wait_for_timeout(200); pg.go_back(); pg.wait_for_timeout(300); ok(not pg.is_visible('#setOverlay.on'), name+' back closes sheet')
        ok('salesnote' in pg.url, name+' still on page')
        # confirm over sheet
        pg.click('header >> text=설정'); pg.click('#setOverlay >> text=판매 기록 모두 지우기'); pg.wait_for_timeout(200)
        ok(pg.is_visible('#confirmOverlay.on'), name+' confirm on top'); 
        box=pg.locator('#confirmOverlay .modal').bounding_box(); ok(box is not None, name+' confirm visible')
        pg.keyboard.press('Escape'); ok(pg.is_visible('#setOverlay.on') and not pg.is_visible('#confirmOverlay.on'), name+' escape closes only confirm')
        pg.keyboard.press('Escape')
        # empty survey msg
        # EN
        pg.click('#langBtn'); ok(pg.inner_text('header').find('Settings')>=0, name+' EN header Settings')
        pg.click('header >> text=Settings'); ok('Saved on this device' in pg.inner_text('#acctSt'), name+' EN')
        if name=='phone': pg.screenshot(path=OUT+'/s3_en.png')
        pg.keyboard.press('Escape'); pg.click('#langBtn')
        # reload restores status
        pg.reload(); pg.click('header >> text=설정'); ok(pg.input_value('#setAcct')=='3333-01-1234567' and pg.inner_text('#acctSt')=='이 기기에 저장됨', name+' reload keeps')
        c.close()
    b.close()
done()
