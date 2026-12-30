"""좁은 폰에서 옆으로 넘치는 곳이 없는지. 360은 갤럭시에서 흔한 폭. 한국어·영어 모두 본다."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok, errs, B, done, launch
from playwright.sync_api import sync_playwright

PAGES = ['', 'exhibition-simulator/', 'exhibition-simulator/guide/', 'inroom/', 'inroom/guide/', 'salesnote/', 'salesnote/guide/',
         'canvas-size/', 'canvas-size/en/', 'artwork-pouch/', 'certificate/', 'certificate/guide/', 'caption/', 'caption/guide/', 'caption/guide/en/', 'login/', 'my/', 'privacy/', 'terms/', '404.html']
W = 'document.documentElement.scrollWidth'

def to_en(pg):   # 다시 여는 쪽도, 그 자리에서 바꾸는 쪽도 있다. 실제 사이트에서는 시간이 걸린다
    for _ in range(60):
        pg.wait_for_timeout(100)
        try:
            if pg.evaluate("document.documentElement.lang==='en'&&document.readyState==='complete'"): return
        except Exception: pass   # 화면이 넘어가는 중
    raise Exception('영어로 바뀌지 않음: ' + pg.url)


with sync_playwright() as p:
    b = launch(p)
    for w in [int(x) for x in os.environ.get('CHECK_W', '320,360,412').split(',')]:
        c = b.new_context(viewport={'width': w, 'height': 740}, is_mobile=True, has_touch=True, locale='ko-KR')
        for path in PAGES:
            pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(B + path); pg.wait_for_timeout(500)
            sw = pg.evaluate(W); ok(sw <= w, f'{w} {path or "홈"} 안 넘침 ({sw})')
            if pg.locator('#langBtn').count() and pg.evaluate("document.documentElement.lang") != 'en':
                pg.evaluate("document.getElementById('langBtn').click()"); to_en(pg)
                pg.wait_for_timeout(250)
                sw = pg.evaluate(W); ok(sw <= w, f'{w} {path or "홈"} 영어 안 넘침 ({sw})')
                pg.evaluate("localStorage.clear()")
            pg.close()
        c.close()
    b.close()
done()
