"""검사 공통: 결과 적기, 주소, 저장 폴더."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                                        # 사이트 저장소
SIM = os.path.join(os.path.dirname(ROOT), 'exhibition-simulator')   # 시뮬레이터 저장소 (옆 폴더)
B = os.environ.get('CHECK_BASE', 'http://127.0.0.1:8790/')
OUT = os.environ.get('CHECK_OUT', os.path.join(HERE, 'out'))
os.makedirs(OUT, exist_ok=True)
ENGINE = os.environ.get('CHECK_ENGINE', 'chrome')   # chrome 또는 webkit(아이폰 사파리 엔진)


def launch(p):
    """검사용 브라우저. CHECK_ENGINE=webkit 이면 사파리 엔진."""
    return p.webkit.launch() if ENGINE == 'webkit' else p.chromium.launch(channel='chrome')


PHONE = dict(viewport={'width': 375, 'height': 812}, is_mobile=True, has_touch=True, device_scale_factor=2)
PC = dict(viewport={'width': 1280, 'height': 800})
errs = []        # 화면 오류(콘솔 error, 스크립트 오류)
fails = []


def ok(c, m):
    print(('PASS ' if c else 'FAIL ') + m)
    if not c:
        fails.append(m)


def done(ignore=()):
    # 'Transition was aborted': 쪽 전환 효과(0.15초)가 끝나기 전에 검사가 다음 쪽으로 넘어가면 크롬이 남기는 알림. 화면 동작과 무관
    real = [e for e in errs if 'goatcounter' not in e.lower() and 'Transition was aborted' not in e and not any(x in e for x in ignore)]
    if real:
        print('ERRORS:', real)
    sys.exit(1 if (fails or real) else 0)
