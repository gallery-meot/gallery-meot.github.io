"""인라인 스크립트를 고친 뒤 CSP 해시를 맞춘다.   python _check/fixhash.py 파일.html ...
- 바뀐 스크립트 수와 안 쓰는 해시 수가 같으면 바꿔 넣는다.
- 안 맞으면 바꾸지 않고 알려 준다(손으로 확인)."""
import re, sys, hashlib, base64


def script_hashes(s):
    # 실행되는 인라인 스크립트만. 데이터 블록(ld+json 등)은 CSP 해시가 필요 없다
    out = []
    for attrs, body in re.findall(r'<script(?![^>]*\bsrc=)([^>]*)>(.*?)</script>', s, re.S):
        t = re.search(r'type="([^"]*)"', attrs)
        if t and t.group(1) not in ('text/javascript', 'module'):
            continue
        out.append(base64.b64encode(hashlib.sha256(body.encode()).digest()).decode())
    return out


def check(path, fix=False):
    s = open(path, encoding='utf-8').read()
    m = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)"', s)
    if not m:
        return 'no-csp', []
    src = re.search(r"script-src ([^;]*)", m.group(1))
    have = re.findall(r"'sha256-([^']+)'", src.group(1) if src else '')
    cur = script_hashes(s)
    missing = [h for h in cur if h not in have]
    data = [base64.b64encode(hashlib.sha256(b.encode()).digest()).decode()
            for b in re.findall(r'<script(?![^>]*\bsrc=)[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', s, re.S)]
    stale = [h for h in have if h not in cur and h not in data]   # ld+json 해시는 그대로 둠
    if not missing:
        return 'ok', []
    if fix and len(stale) == len(missing):
        for a, b in zip(stale, missing):
            s = s.replace(f"'sha256-{a}'", f"'sha256-{b}'")
        open(path, 'w', encoding='utf-8', newline='').write(s)
        return 'fixed', missing
    return 'missing', missing


if __name__ == '__main__':
    for p in sys.argv[1:]:
        r, m = check(p, fix=True)
        print(p, r, len(m) if m else '')
