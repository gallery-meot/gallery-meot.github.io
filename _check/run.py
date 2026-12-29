"""올리기 전 검사 — 한 번에 모두 돌린다.

    python _check/run.py              이 컴퓨터의 파일로 검사 (사이트+시뮬레이터 저장소를 같이 띄움)
    python _check/run.py live         실제 사이트(gallerymeot.com)로 검사
    python _check/run.py 판매노트      이름에 '판매노트'가 들어간 검사만
    python _check/run.py live 로그인   섞어 써도 됨
    python _check/run.py webkit       아이폰 사파리 엔진(WebKit)으로 검사

결과 그림은 _check/out/ 에 남는다. 이 폴더(_check)는 _로 시작해서 사이트에 올라가지 않는다."""
import os, sys, time, subprocess, threading, functools, http.server

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SIM = os.path.join(os.path.dirname(ROOT), 'exhibition-simulator')
PORT = 8790

CHECKS = [  # (이름, 파일, 브라우저 필요)
    ('정적 검사 (CSP 해시·비밀 키·SRI)', 'static_check.py', False),
    ('판매노트 설정', 'tests/salesnote_settings.py', True),
    ('판매노트 판매·되돌리기', 'tests/salesnote_sell.py', True),
    ('시뮬레이터 폰 메뉴', 'tests/sim_phone_menu.py', True),
    ('시뮬레이터 폰 벽', 'tests/sim_phone_wall.py', True),
    ('크기표 → 도구 연결', 'tests/size_links.py', True),
    ('인룸', 'tests/inroom.py', True),
    ('로그인', 'tests/login.py', True),
    ('글꼴', 'tests/fonts.py', True),
    ('작품 보증서', 'tests/certificate.py', True),
    ('전시 캡션', 'tests/caption.py', True),
    ('전시 캡션 값 지키기', 'tests/caption_safe.py', True),
    ('좁은 폰 넘침', 'tests/narrow.py', True),
    ('접근성', 'tests/a11y.py', True),
]


class Both(http.server.SimpleHTTPRequestHandler):
    """사이트 저장소를 내주고, /exhibition-simulator/ 는 시뮬레이터 저장소에서 내준다(실제 사이트와 같은 모양)."""
    def translate_path(self, path):
        p = path.split('?', 1)[0].split('#', 1)[0]
        if p == '/exhibition-simulator' or p.startswith('/exhibition-simulator/'):
            rel = p[len('/exhibition-simulator'):].lstrip('/')
            full = os.path.join(SIM, *rel.split('/'))
            return os.path.join(full, 'index.html') if os.path.isdir(full) else full
        return super().translate_path(path)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); super().end_headers()

    def log_message(self, *a):
        pass


def main():
    args = sys.argv[1:]
    live = 'live' in args
    engine = 'webkit' if 'webkit' in args else 'chrome'
    words = [a for a in args if a not in ('live', 'webkit')]
    if live:
        base = 'https://gallerymeot.com/'
    else:
        if not os.path.isdir(SIM):
            sys.exit('시뮬레이터 저장소가 옆 폴더에 없습니다: ' + SIM)
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Both, directory=ROOT))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{PORT}/'
    env = dict(os.environ, CHECK_BASE=base, CHECK_ENGINE=engine, PYTHONIOENCODING='utf-8')
    todo = [c for c in CHECKS if not words or any(w in c[0] or w in c[1] for w in words)]
    print(f'검사 {len(todo)}개 · {base} · {engine}\n')
    results = []
    for name, f, _ in todo:
        t = time.time()
        r = subprocess.run([sys.executable, os.path.join(HERE, f)], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
        out = (r.stdout or '') + (r.stderr or '')
        bad = [l for l in out.splitlines() if l.startswith(('FAIL', 'ERRORS', 'Traceback')) or 'Error:' in l]
        good = r.returncode == 0
        results.append((name, good))
        print(f"{'통과' if good else '실패'}  {name}  ({time.time() - t:.0f}초)")
        if not good:
            for l in (bad or out.splitlines()[-8:])[:15]:
                print('      ' + l[:300])
    n = sum(1 for _, g in results if not g)
    print('\n' + ('모두 통과' if not n else f'{n}개 실패 — 위 내용을 확인해 주십시오'))
    sys.exit(1 if n else 0)


if __name__ == '__main__':
    main()
