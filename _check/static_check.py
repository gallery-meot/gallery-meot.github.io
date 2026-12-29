"""브라우저 없이 보는 검사: CSP 해시, 위험한 CSP, 비밀 키, 외부 파일 무결성(SRI)."""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import ok, ROOT, SIM, done
from fixhash import check

SKIP = {'.git', 'node_modules', '_check', 'NVIDIA Corporation'}


def files(root, exts):
    for d, ds, fs in os.walk(root):
        # 사이트 저장소 안의 exhibition-simulator 폴더는 git이 무시하는 옛 사본이라 건너뜀(진짜는 옆 저장소)
        ds[:] = [x for x in ds if x not in SKIP and not (d == ROOT and x == 'exhibition-simulator')]
        for f in fs:
            if f.endswith(exts):
                yield os.path.join(d, f)


KEYS = [(r'sb_secret_[A-Za-z0-9_-]{10,}', 'Supabase 비밀 키'),
        (r'\bre_[A-Za-z0-9]{8,}_[A-Za-z0-9]{8,}', 'Resend 키'),
        (r'\bsk-[A-Za-z0-9]{20,}', 'API 비밀 키'),
        (r'"role"\s*:\s*"service_role"', 'service_role 토큰'),
        (r'-----BEGIN [A-Z ]*PRIVATE KEY-----', '개인 키')]

for root in (ROOT, SIM):
    name = os.path.basename(root)
    for p in files(root, ('.html',)):
        rel = name + '/' + os.path.relpath(p, root).replace('\\', '/')
        s = open(p, encoding='utf-8', errors='ignore').read()
        r, miss = check(p)
        if r != 'no-csp':
            ok(r == 'ok', f'CSP 해시 맞음: {rel}' + (f' (빠짐 {len(miss)}개 → python _check/fixhash.py {rel})' if miss else ''))
            csp = re.search(r'Content-Security-Policy" content="([^"]*)"', s).group(1)
            sc = re.search(r"script-src ([^;]*)", csp)
            ok(not sc or ("'unsafe-inline'" not in sc.group(1) and "'unsafe-eval'" not in sc.group(1)),
               f'스크립트 CSP에 unsafe 없음: {rel}')
        for tag in re.findall(r'<(?:link|script)\b[^>]*\b(?:href|src)="https://[^"]*"[^>]*>', s):
            if tag.startswith('<link') and 'stylesheet' not in tag:
                continue
            if 'goatcounter' in tag:
                continue
            url = re.search(r'(?:href|src)="([^"]*)"', tag).group(1)
            ok('integrity="sha' in tag, f'외부 파일 무결성(SRI): {rel} {url[:70]}')
    for p in files(root, ('.html', '.js', '.css', '.json', '.txt', '.md', '.sql', '.ts', '.toml', '.yml', '.env')):
        rel = name + '/' + os.path.relpath(p, root).replace('\\', '/')
        s = open(p, encoding='utf-8', errors='ignore').read()
        for pat, label in KEYS:
            m = re.search(pat, s)
            if m:
                ok(False, f'비밀 키 의심({label}): {rel} "{m.group(0)[:12]}…"')
# 글자·폭 기준(meot.css v1.2): 도구 작업 화면을 뺀 쪽은 글자 크기와 본문 폭을 숫자로 적지 않는다
PAGES = [os.path.join(ROOT, *x.split('/'), 'index.html') for x in ('', 'about', 'contact', 'login', 'my', 'privacy', 'privacy/en', 'terms', 'terms/en', 'canvas-size', 'canvas-size/en', 'artwork-pouch', 'certificate/guide', 'certificate/guide/en', 'caption/guide', 'caption/guide/en', 'inroom/guide', 'inroom/guide/en', 'salesnote/guide', 'salesnote/guide/en')]
PAGES += [os.path.join(ROOT, '404.html'), os.path.join(SIM, 'guide', 'index.html'), os.path.join(SIM, 'guide', 'en', 'index.html')]
for p in PAGES:
    rel = os.path.relpath(p, os.path.dirname(ROOT)).replace('\\', '/')
    s = open(p, encoding='utf-8').read()
    css = ''.join(re.findall(r'<style>(.*?)</style>', s, re.S)) + ''.join('x{' + a + '}' for a in re.findall(r' style="([^"]*)"', s))
    # 크기표의 폰 표만 화면 폭에 맞춰 줄어든다(clamp)
    bad = [m for m in re.findall(r'font(?:-size)?:\s*([^;}]*)', css) if re.search(r'\d(?:px|rem|em)\b', re.sub(r'var\([^)]*\)|clamp\(10\.5px[^)]*\)', '', m))]
    ok(not bad, f'글자 크기는 기준 이름표만: {rel}' + (f' ({bad[:3]})' if bad else ''))
    ok('var(--meot-w-' in css, f'본문 폭은 기준 이름표: {rel}')
# 처음 언어는 늘 한국어: 브라우저 언어로 고르면 구글 로봇이 한국어 주소를 영어로 읽는다(12/26 확인)
for p in PAGES + [os.path.join(ROOT, x, 'index.html') for x in ('inroom', 'salesnote', 'certificate', 'caption')] + [os.path.join(SIM, 'index.html')]:
    s = open(p, encoding='utf-8').read()
    ok(not re.search(r"\^ko/i\.test\(navigator\.language", s), '처음 언어가 한국어: ' + os.path.relpath(p, os.path.dirname(ROOT)).replace('\\', '/'))
import make_canvas_en
ok(make_canvas_en.same(), '크기표 영어판이 한국어판과 맞음 (다르면 python _check/make_canvas_en.py)')
print('정적 검사 끝')
done()
