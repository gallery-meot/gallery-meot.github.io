"""로그인 토큰 갱신(/auth.js)과 이메일 링크 확인 화면. Supabase는 가짜 응답으로 대신한다(실제 계정 안 씀)."""
import sys, os, json, time, base64
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok, errs, B, OUT, done
from playwright.sync_api import sync_playwright

SB = 'https://kokvgluncbendavrhomq.supabase.co'
JWT = 'e30.' + base64.urlsafe_b64encode(b'{"sub":"11111111-2222-4333-8444-555555555555"}').decode().rstrip('=') + '.x'
OLD = json.dumps({'access_token': 'A1', 'refresh_token': 'R1', 'expires_at': 1})
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome'); c = b.new_context(viewport={'width': 375, 'height': 812})
    pg = c.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
    calls = {'refresh': 0}; mode = {'r': 'ok'}

    def h(route):
        u = route.request.url
        if 'grant_type=refresh_token' in u:
            calls['refresh'] += 1; time.sleep(0.3)
            if mode['r'] == 'net': return route.abort()
            if mode['r'] == '400': return route.fulfill(status=400, content_type='application/json', body='{"error":"invalid_grant"}')
            return route.fulfill(status=200, content_type='application/json', body=json.dumps({'access_token': JWT, 'refresh_token': 'R2', 'expires_in': 3600}))
        if u.endswith('/auth/v1/user'):
            return route.fulfill(status=200, content_type='application/json', body=json.dumps({'id': 'u1', 'email': 'test@example.com', 'user_metadata': {}, 'app_metadata': {'welcome_sent_at': 'x'}}))
        return route.fulfill(status=200, content_type='application/json', body='[]')
    c.route(SB + '/**', h)
    sess = lambda: json.loads(pg.evaluate("localStorage.getItem('meot_session')") or 'null')

    pg.goto(B); ok(pg.evaluate("typeof MEOT_AUTH") == 'object', '/auth.js 불러옴(CSP 통과)')
    pg.evaluate(f"localStorage.setItem('meot_session',{json.dumps(OLD)})")
    r = pg.evaluate("Promise.all([MEOT_AUTH.session(),MEOT_AUTH.session(),MEOT_AUTH.session()]).then(a=>a.map(x=>x&&x.access_token))")
    ok(r == [JWT] * 3 and calls['refresh'] == 1, '한 페이지에서 세 번 불러도 갱신은 한 번')
    pg2 = c.new_page(); pg2.goto(B)
    pg.evaluate(f"localStorage.setItem('meot_session',{json.dumps(OLD)})"); calls['refresh'] = 0
    hs = [pg.evaluate_handle("MEOT_AUTH.session()"), pg2.evaluate_handle("MEOT_AUTH.session()")]
    vals = [x.json_value() for x in hs]
    ok(calls['refresh'] == 1 and all(v and v['access_token'] == JWT for v in vals), '탭 두 개에서도 갱신은 한 번')
    pg2.close()
    pg.evaluate(f"localStorage.setItem('meot_session',{json.dumps(OLD)})"); mode['r'] = 'net'
    ok(pg.evaluate("MEOT_AUTH.session().then(x=>[x,!!localStorage.getItem('meot_session')])") == [None, True], '인터넷 끊김: 로그인 정보 남김')
    mode['r'] = '400'
    ok(pg.evaluate("MEOT_AUTH.session().then(x=>[x,!!localStorage.getItem('meot_session')])") == [None, False], '서버가 거절: 로그인 정보 지움')
    mode['r'] = 'ok'
    pg.evaluate("localStorage.clear()")
    pg.goto(B + 'login/#access_token=AX&refresh_token=RX&expires_in=3600&type=magiclink'); pg.wait_for_timeout(1200)
    ok(pg.is_visible('#vAsk') and pg.inner_text('#askTo') == 'test@example.com', '이 기기에서 안 보낸 링크: 계정 보여 주고 묻기')
    ok(sess() is None, '묻는 동안 로그인 안 됨')
    pg.screenshot(path=OUT + '/login_ask.png')
    pg.click('#askNo'); ok(pg.is_visible('#vOut') and sess() is None, '취소 → 로그인 화면, 로그인 안 됨')
    pg.goto('about:blank'); pg.goto(B + 'login/#access_token=AX&refresh_token=RX&expires_in=3600'); pg.wait_for_timeout(1000)
    with pg.expect_navigation():
        pg.click('#askYes')
    pg.wait_for_timeout(500)
    ok('/login/' not in pg.url and (sess() or {}).get('access_token') == 'AX', '로그인 누름 → 로그인되고 첫 화면')
    pg.evaluate("localStorage.clear();localStorage.setItem('meot_email_sent',JSON.stringify({t:Date.now()}))")
    pg.goto(B + 'login/#access_token=AY&refresh_token=RY&expires_in=3600'); pg.wait_for_timeout(1500)
    ok('/login/' not in pg.url and (sess() or {}).get('access_token') == 'AY', '이 기기에서 보낸 링크: 바로 로그인')
    pg.evaluate(f"localStorage.setItem('meot_session',{json.dumps(OLD)})"); calls['refresh'] = 0
    pg.goto(B + 'my/'); pg.wait_for_timeout(1500)
    ok('/my/' in pg.url and calls['refresh'] == 1, '내 페이지: 만료된 토큰 한 번 갱신')
    pg.goto(B + 'exhibition-simulator/'); pg.wait_for_timeout(1500)
    ok(pg.evaluate("cloudSession().then(s=>s&&s.access_token)") == JWT, '시뮬레이터도 /auth.js로 로그인 정보 읽음')
    b.close()
done()
