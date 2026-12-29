"""전시 캡션: 처음 채우기 → 저장 → 받기, 다른 도구에서 가져오기, 작품함 연동(흉내)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok, errs, B, OUT, done, PHONE, PC, launch
from playwright.sync_api import sync_playwright
U = B + 'caption/'
# 시뮬레이터 저장소에 작품을 넣는다(시뮬레이터가 만든 저장소에만 쓴다)
SEED = """async()=>{const d=await new Promise((r,j)=>{const q=indexedDB.open('exhibit-sim');q.onsuccess=()=>r(q.result);q.onerror=()=>j(q.error)});
 const t=d.transaction('kv','readwrite');t.objectStore('kv').put({S:{artist:'멋쟁이',artworks:[{id:'a1',title:'예시 작품 1',year:'2026',medium:'캔버스에 아크릴',price:'1,200,000원',w:120,h:90},{id:'a2',title:'예시 작품 2',year:'2025',medium:'',price:'문의',w:53,h:45.5,guess:1}]},U:{},savedAt:9e12},'proj:zz');
 await new Promise(r=>t.oncomplete=r);d.close()}"""
FAKE = """window.__db=[{id:'w1',title:'예시 작품 3',year:'2025',medium:'캔버스에 유채',price:'600000',cur:'KRW',h:'50',w:'50'}];window.__sent=[];
window.MEOT_WORKS={on:()=>true,uid:()=>'u1',list:async()=>window.__db.map(x=>({...x})),patch:async(id,f)=>{window.__sent.push([id,f]);Object.assign(window.__db.find(x=>x.id===id),f)}};"""

def till(pg, js):   # wait_for_function은 사파리 엔진에서 CSP에 막힐 때가 있어 직접 기다린다
    for _ in range(50):
        if pg.evaluate(js): return
        pg.wait_for_timeout(100)
    raise Exception('기다리다 끝남: ' + js)


with sync_playwright() as p:
    b = launch(p)
    for name, kw in (('phone', PHONE), ('pc', PC)):
        if os.environ.get('CHECK_VIEW', name) != name: continue   # 한 화면만: CHECK_VIEW=pc
        c = b.new_context(**kw, accept_downloads=True); pg = c.new_page(); pg.set_default_timeout(8000)
        pg.on('console', lambda m: m.type == 'error' and errs.append(m.text)); pg.on('pageerror', lambda e: errs.append(str(e)))
        cap = lambda i=0: pg.evaluate(f'capAlt(S.works[{i}])')
        shot = lambda n: (pg.wait_for_timeout(250), pg.screenshot(path=os.path.join(OUT, f'caption_{name}_{n}.png')))
        pg.goto(U); pg.wait_for_load_state('networkidle'); shot('first')
        ok(pg.evaluate("indexedDB.databases?indexedDB.databases().then(a=>a.every(d=>d.name!=='exhibit-sim')):true"), name + ' 시뮬레이터 저장소를 새로 만들지 않음')
        ok(pg.locator('[data-s=price]').count() == 1, name + ' 가격 칸이 처음부터 있음')
        pg.click('#simBtn0'); pg.wait_for_selector('#pickBox .empty'); ok(True, name + ' 가져올 것이 없으면 알려 줌'); pg.click('#pickLayer .xbtn')
        nx = lambda: pg.click('#nextBtn')
        pg.click('#mainBtn'); pg.fill('#i-artist', '멋쟁이'); nx(); pg.fill('#i-t', '여름의 편지'); nx(); pg.click('[data-m]>>nth=0'); nx()
        pg.fill('#i-h', '90'); nx(); ok('세로와 가로' in pg.inner_text('#m-hw'), name + ' 크기를 반만 쓰면 멈춤')
        pg.fill('#i-w', '120'); nx(); pg.fill('#i-y', '2026'); pg.wait_for_timeout(600)
        pg.reload(); ok(pg.locator('.sl.ok').count() == 5, name + ' 쓰던 칸이 다시 열어도 남음')
        pg.click('#mainBtn'); pg.fill('#i-p', '1200000'); nx(); pg.wait_for_selector('#grid canvas')
        ok(cap() == '멋쟁이, 여름의 편지, 캔버스에 유채, 90 × 120 cm, 2026, 1,200,000원', name + ' 캡션 글 ' + cap())
        ok(pg.evaluate("JSON.parse(localStorage.meot_artist).n") == '멋쟁이', name + ' 작가명을 다른 도구와 나눔')
        pg.click('#fmtBtn'); shot('layout'); ok(pg.locator('#onBox [data-on]').count() == 8 and '스티커' not in pg.inner_text('#fmtLayer'), name + ' 스티커 항목 없음')
        pg.uncheck('[data-on=price]'); ok('1,200,000' not in cap(), name + ' 가격 끔'); pg.check('[data-on=price]')
        for k in ('line', 'kr', 'solo', 'base'):
            pg.click(f'[data-pre={k}]'); ok(pg.get_attribute(f'[data-pre={k}]', 'aria-pressed') == 'true', name + ' 배치 ' + k)
        pg.click('#fmtLayer .xbtn')
        with pg.expect_download() as d: pg.click('#grid .one')
        ok(d.value.suggested_filename == '캡션_여름의 편지.jpg' and os.path.getsize(d.value.path()) > 20000, name + ' 한 번에 이미지 받기')
        # 다른 도구에 넣은 작품
        pg.goto(B + 'exhibition-simulator/'); pg.wait_for_timeout(1500); pg.evaluate(SEED)
        pg.evaluate("""localStorage.setItem('meot_cert_draft',JSON.stringify({title:'예시 작품 4',year:'2025',medium:'종이에 수채',h:'100',w:'60',fmt:'edition',edn:'1',edt:'7'}));
          localStorage.setItem('ub_products',JSON.stringify([{id:'p1',name:'예시 작품 5',price:800000,stock:1}]))""")
        pg.goto(U + '?from=sim'); pg.wait_for_selector('#pickBox [data-p]')
        ok('from' not in pg.url and pg.locator('#pickBox [data-p]').count() == 4 and pg.locator('#pickBox [data-p]:checked').count() == 2, name + ' 세 도구의 작품 4점, 시뮬레이터 2점은 골라 둠'); shot('pick')
        for i in (2, 3): pg.check(f'#pickBox [data-p="{i}"]')
        pg.click('#pickOk'); till(pg, 'S.works.length===5'); shot('list')
        ok('90 × 120 cm, 2026, 1,200,000원' in cap(1), name + ' 시뮬레이터 ' + cap(1))
        ok('cm' not in cap(2) and '가격 문의' in cap(2), name + ' 크기 확인 전 작품은 크기를 비움 ' + cap(2))
        ok('ed. 1/7' in cap(3) and '800,000원' in cap(4), name + ' 보증서·판매노트 ' + cap(3))
        # 시뮬레이터에서 고치면 따라오고, 여기서 고친 칸은 그대로
        pg.evaluate("S.works[1].t='내가 고친 제목';saveNow()")
        pg.goto(B + 'exhibition-simulator/'); pg.wait_for_timeout(800); pg.evaluate(SEED.replace("title:'예시 작품 1',year:'2026'", "title:'바뀐 제목',year:'2024'"))
        pg.goto(U); till(pg, "S.works[1].y==='2024'"); ok(pg.evaluate('S.works[1].t') == '내가 고친 제목', name + ' 바뀐 칸만 따라오고 고친 칸은 지킴')
        pg.add_init_script("if(!localStorage.__x){localStorage.__x=1;localStorage.meot_caption_v1='{\"works\":[null,{\"t\":5,\"id\":\"<b>\"}],\"fmt\":{\"order\":[1]}}'}")
        pg.reload(); pg.wait_for_timeout(300); ok(pg.is_visible('#foot'), name + ' 저장값이 깨져도 열림')
        # 이름 없는 작품 둘은 둘 다 나오고 '무제'를 저절로 쓰지 않음
        pg.goto(B + 'exhibition-simulator/'); pg.wait_for_timeout(800); pg.evaluate(SEED.replace("title:'예시 작품 1',year:'2026',medium:'캔버스에 아크릴',price:'1,200,000원',w:120,h:90", "title:'무제',w:53,h:45.5").replace("title:'예시 작품 2',year:'2025',medium:'',price:'문의',w:53,h:45.5,guess:1", "title:'무제',w:53,h:45.5"))
        pg.goto(U); pg.wait_for_timeout(400); r = pg.evaluate("sources().then(g=>g.find(x=>x[0]==='sim')[1].map(x=>x.t))"); ok(r == ['', ''], name + f' 이름 없는 작품 {r}')
        # 예시는 저장하지 않음
        pg.evaluate("localStorage.removeItem('meot_caption_v1');clearTimeout(saveT);saveT=0"); pg.reload(); pg.click('#demoBtn'); pg.wait_for_timeout(700); shot('demo')
        ok(pg.locator('#grid canvas').count() == 5 and '예시 작품' not in (pg.evaluate('localStorage.meot_caption_v1') or ''), name + ' 예시는 저장 안 함')
        pg.click('#mainBtn'); shot('download')
        with pg.expect_download(timeout=60000) as d: pg.click('#dlPdf')
        ok(open(d.value.path(), 'rb').read(5) == b'%PDF-', name + ' PDF')
        pg.keyboard.press('Escape'); pg.click('#subBtn'); ok(pg.is_visible('#first'), name + ' 예시 지우면 처음 화면')
        # 뒤로 가기는 창부터 닫음
        pg.click('#fmtBtn'); pg.go_back(); pg.wait_for_timeout(300); ok(pg.is_hidden('#fmtLayer') and '/caption/' in pg.url, name + ' 뒤로 가기로 창 닫힘')
        # 영어
        pg.evaluate("localStorage.setItem('exhibit-sim-lang','en')"); pg.reload(); pg.click('#demoBtn'); pg.wait_for_timeout(500); shot('en')
        for q in ('#fmtBtn', '#mainBtn'):
            pg.click(q); pg.wait_for_timeout(300); shot('en' + q[1:]); pg.keyboard.press('Escape')
        t = pg.evaluate("document.body.innerText.replace('KO','')"); import re
        ok(not re.search('[가-힣]', t), name + ' 영어 화면에 한글 없음 ' + ' '.join(re.findall('[가-힣]+', t)[:5]))
        ok(re.search(r'[가-힣]', cap()) is None, name + ' 영어 캡션 ' + cap())
        c.close()
        # 작품함(아직 공개 전)을 흉내 내어 연동만 확인
        c = b.new_context(**kw); c.add_init_script(FAKE); pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(U); till(pg, 'S.works.length===1'); ok('50 × 50 cm, 2025, 600,000원' in cap(), name + ' 작품함 작품은 캡션이 바로 보임')
        pg.click('.cp'); pg.fill('#i-y', '2026'); pg.click('#editLayer .xbtn'); till(pg, '__sent.length>0')
        ok(pg.evaluate('JSON.stringify(__sent)') == '[["w1",{"year":"2026"}]]', name + ' 고친 칸만 작품함으로 보냄')
        pg.click('.cp'); pg.click('#delBtn'); pg.wait_for_timeout(600); pg.reload(); pg.wait_for_timeout(700); ok(pg.evaluate('S.works.length') == 0, name + ' 뺀 작품은 다시 들어오지 않음')
        c.close()
    b.close()
done()
