import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok, errs, B, OUT, done
from playwright.sync_api import sync_playwright

# 글꼴은 쓰는 글자만 받는 판. 그림으로 받을 때 드문 글자도 Pretendard로 그려지는지
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome'); pg = b.new_page(viewport={'width': 1280, 'height': 800})
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(B + 'exhibition-simulator/'); pg.evaluate('localStorage.clear()'); pg.goto(B + 'exhibition-simulator/?ho=F10'); pg.wait_for_timeout(2000)
    pg.locator('#sizeModal .btn.primary').last.click(); pg.wait_for_timeout(500)
    pg.evaluate("S.artworks[0].title='뷁똠쀍 작품';S.title='쀏쀍 전시'")
    pg.evaluate("ensureImages()"); pg.wait_for_timeout(2500)
    ok(pg.evaluate("document.fonts.check('700 16px Pretendard','뷁똠쀍쀏')"), '드문 글자 미리 받음')
    ok(pg.evaluate("document.fonts.check('600 16px Pretendard','중심 기준선 바닥에서')"), '그림 글자 미리 받음')
    with pg.expect_download() as d:
        pg.evaluate("exportWallPNG()")
    d.value.save_as(OUT + '/font_wall.png'); ok(True, '벽 그림 받기')
    pg.goto(B + 'inroom/'); pg.wait_for_timeout(2500)
    ok(pg.evaluate("document.fonts.check('600 16px Pretendard','눌러서 내 작품 사진 넣기')"), '인룸 그림 글자 받음')
    b.close()
done()
