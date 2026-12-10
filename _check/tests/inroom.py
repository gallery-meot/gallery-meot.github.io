import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok, errs, B, OUT, done
from playwright.sync_api import sync_playwright
from PIL import Image

big = os.path.join(OUT, 'big.jpg')
Image.new('RGB', (6000, 4000), '#c9b').save(big)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome'); ctx = b.new_context(locale='ko-KR')
    # 예시 방 사진을 2초 늦게 보내 느린 인터넷 흉내
    def slow(route):
        import time; time.sleep(2); route.continue_()
    ctx.route('**/inroom/rooms/*.jpg', slow)
    pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
    pg.goto(B + 'inroom/'); pg.wait_for_timeout(4000)
    ok(pg.evaluate("typeof S==='object'"), '인룸 열림')
    pg.evaluate("useRoom(ROOMS[1])"); pg.wait_for_timeout(100)
    pg.set_input_files('#roomFile' if pg.locator('#roomFile').count() else 'input[type=file] >> nth=1', big)
    pg.wait_for_timeout(3500)
    ok(pg.evaluate("S.room===null"), '내 방 사진이 예시 사진보다 늦게 와도 내 사진이 남음')
    pg.evaluate("S.pl.dx=0"); pg.locator('#saveBtn').focus(); pg.keyboard.press('ArrowRight')
    ok(pg.evaluate("S.pl.dx") == 0, '버튼에 있을 때 화살표는 그림을 안 움직임')
    pg.evaluate("document.getElementById('cv').focus()"); pg.keyboard.press('ArrowRight')
    ok(pg.evaluate("S.pl.dx") == 1, '그림에 있을 때 화살표로 1 움직임')
    pg.screenshot(path=OUT + '/inroom.png')
    b.close()
done()
