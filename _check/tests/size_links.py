import sys,os
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok,errs,B,OUT,ROOT,done,PHONE,PC
from playwright.sync_api import sync_playwright
B=B+''
with sync_playwright() as p:
    b=p.chromium.launch(channel='chrome')
    for name,kw in [('phone',dict(viewport={'width':375,'height':812},is_mobile=True,has_touch=True,device_scale_factor=2)),('pc',dict(viewport={'width':1280,'height':800}))]:
        c=b.new_context(**kw,locale='ko-KR'); pg=c.new_page()
        pg.on('pageerror',lambda e: errs.append(name+' '+pg.url+' '+str(e))); pg.on('console',lambda m: m.type=='error' and 'Failed to load' not in m.text and errs.append(name+' '+pg.url+' '+m.text))
        pg.goto(B+'canvas-size/'); pg.wait_for_timeout(500)
        ok(not pg.is_visible('#to'), name+' links hidden before pick')
        pg.click('button[data-k="P"][data-n="10"]'); pg.wait_for_timeout(700)
        ok(pg.is_visible('#to') and pg.get_attribute('#toSim','href').endswith('?ho=P10'), name+' links after pick')
        if name=='phone': pg.screenshot(path=OUT+'/c7_chart.png')
        # simulator
        pg.evaluate("localStorage.clear()")
        pg.click('#toSim'); pg.wait_for_timeout(2000)
        ok(pg.is_visible('#sizeModal.show'), name+' sim modal open')
        ok('ho=' not in pg.url, name+' sim url cleaned')
        if name=='phone': pg.screenshot(path=OUT+'/c7_sim.png')
        txt=pg.inner_text('#sizeModal')
        ok('53' in txt and '40.9' in txt, name+' sim modal shows 53 x 40.9')
        # confirm
        btn=pg.locator('#sizeModal .btn.primary').last; btn.click(); pg.wait_for_timeout(800)
        art=pg.evaluate("S.artworks.map(a=>[a.w,a.h,a.sizeType,a.sizeNo])")
        ok(len(art)==1 and art[0][0]==40.9 and art[0][1]==53, name+' sim hung %s'%art)
        pg.reload(); pg.wait_for_timeout(1500); ok(not pg.is_visible('#sizeModal.show'), name+' sim reload no modal')
        # inroom
        pg.goto(B+'inroom/?ho=M30&ref=x'); pg.wait_for_timeout(2500)
        a=pg.evaluate("[S.art.h,S.art.w,!!S.art.guess]"); ok(a[0]==90.9 and a[1]==60.6 and not a[2], name+' inroom size %s'%a)
        ok('ho=' not in pg.url and 'ref=x' in pg.url, name+' inroom url '+pg.url)
        ok(pg.input_value('#hCm') in ('90.9','90.90') , name+' inroom hCm '+pg.input_value('#hCm'))
        if name=='phone': pg.screenshot(path=OUT+'/c7_room.png')
        pg.wait_for_timeout(800); pg.reload(); pg.wait_for_timeout(2500)
        a=pg.evaluate("[S.art.h,S.art.w]"); ok(a==[90.9,60.6], name+' inroom kept after reload %s'%a)
        # pouch
        pg.goto(B+'artwork-pouch/?ho=S20'); pg.wait_for_timeout(1200)
        ok(pg.input_value('#h')=='60.6' and pg.input_value('#w')=='60.6' and pg.input_value('#ho')=='20', name+' pouch filled')
        ok('세로 60.6 × 가로 60.6' in pg.inner_text('#addBtn'), name+' pouch add btn')
        ok('ho=' not in pg.url, name+' pouch url cleaned')
        if name=='phone': pg.screenshot(path=OUT+'/c7_pouch.png')
        pg.goto(B+'artwork-pouch/?ho=Z99'); pg.wait_for_timeout(800); ok(True, name+' bad param no crash')
        c.close()
    b.close()
done()
