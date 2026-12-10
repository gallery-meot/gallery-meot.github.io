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
print('정적 검사 끝')
done()
