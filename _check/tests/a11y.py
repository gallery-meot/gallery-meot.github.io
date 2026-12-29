"""접근성 자동 검사(axe-core). 기본 화면 × 폰·PC, 그리고 창을 연 상태."""
import sys, os, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok, errs, B, HERE, PHONE, PC, done, launch
from playwright.sync_api import sync_playwright

VER = '4.10.3'
cache = os.path.join(HERE, '.cache'); os.makedirs(cache, exist_ok=True)
axe_path = os.path.join(cache, f'axe-{VER}.min.js')
if not os.path.exists(axe_path):
    urllib.request.urlretrieve(f'https://cdn.jsdelivr.net/npm/axe-core@{VER}/axe.min.js', axe_path)
AXE = open(axe_path, encoding='utf-8').read()
# 네이버 로그인 버튼의 글자만 뺌: 초록 바탕·흰 글자는 네이버가 정한 색(12/8 심사 통과)이라 대비 기준(4.5)에 못 미쳐도 바꾸지 않음
RUN = ("axe.run({include:[document],exclude:['#nBtn>span']},{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice']}})"
       ".then(r=>r.violations.map(v=>v.id+' ('+v.impact+') '+v.nodes.slice(0,3).map(n=>n.target.join(' ')).join(' / ')))")
PAGES = ['', 'exhibition-simulator/', 'exhibition-simulator/guide/', 'inroom/', 'inroom/guide/', 'salesnote/', 'salesnote/guide/',
         'canvas-size/', 'canvas-size/en/', 'artwork-pouch/', 'certificate/', 'certificate/guide/', 'caption/', 'caption/guide/', 'caption/guide/en/', 'login/', 'my/', 'privacy/', 'terms/', '404.html']


def chk(pg, label):
    if not pg.evaluate("typeof axe!=='undefined'"):
        pg.add_script_tag(content=AXE)
    v = pg.evaluate(RUN)
    ok(not v, label + ('' if not v else ' → ' + ' | '.join(v)))


with sync_playwright() as p:
    b = launch(p)
    for vn, vo in (('폰', PHONE), ('PC', PC)):
        c = b.new_context(bypass_csp=True, **vo)     # 검사 스크립트를 넣으려고 CSP만 끔
        for path in PAGES:
            pg = c.new_page(); pg.goto(B + path, wait_until='load'); pg.wait_for_timeout(1200)
            chk(pg, f'{vn} /{path}'); pg.close()
        pg = c.new_page()
        pg.goto(B + 'salesnote/'); pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(800)
        pg.click('[data-click="openProductModal"]>>visible=true'); pg.wait_for_timeout(400); chk(pg, vn + ' 판매노트 상품 추가 창')
        pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
        pg.click('[data-click="openSet"]>>visible=true'); pg.wait_for_timeout(400); chk(pg, vn + ' 판매노트 설정')
        pg.keyboard.press('Escape'); pg.click('#tabBtn-inv'); pg.wait_for_timeout(300); chk(pg, vn + ' 판매노트 재고 탭')
        pg.click('#tabBtn-log'); pg.wait_for_timeout(300); chk(pg, vn + ' 판매노트 기록 탭')
        pg.goto(B + 'exhibition-simulator/'); pg.evaluate("localStorage.clear()")
        pg.goto(B + 'exhibition-simulator/?ho=F10'); pg.wait_for_timeout(1500); chk(pg, vn + ' 시뮬레이터 크기 창')
        pg.locator('#sizeModal .btn.primary').last.click(); pg.wait_for_timeout(600); chk(pg, vn + ' 시뮬레이터 작품 1점')
        if vn == '폰':
            pg.click('#moreBtn'); pg.wait_for_timeout(300); chk(pg, vn + ' 시뮬레이터 메뉴 열림')
        pg.goto(B + 'canvas-size/'); pg.wait_for_timeout(600); pg.locator('td button').first.click(); pg.wait_for_timeout(300); chk(pg, vn + ' 크기표 호수 고름')
        pg.goto(B + 'login/'); pg.wait_for_timeout(600); pg.click('#send', force=True); pg.wait_for_timeout(300); chk(pg, vn + ' 로그인 동의 안내')
        c.close()
    b.close()
done()
