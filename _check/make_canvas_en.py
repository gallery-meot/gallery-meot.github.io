"""크기표 영어판(canvas-size/en/index.html)을 한국어판에서 만든다.   python _check/make_canvas_en.py
한국어판(canvas-size/index.html)의 data-en* 글을 꺼내 쓰므로, 영어 문구도 한국어판에서 고치고 이 파일을 다시 돌린다.
영어판을 직접 고치지 않는다(다시 만들면 사라짐)."""
import os, re, sys, json, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KO = os.path.join(ROOT, 'canvas-size', 'index.html')
EN = os.path.join(ROOT, 'canvas-size', 'en', 'index.html')
URL = 'https://gallerymeot.com/canvas-size/'
TITLE = 'Korean Canvas Size Chart (Ho) in cm and Inches'
DESC = ('Korean canvas sizes from 0 to 500 ho, in cm and inches. 10 ho is 53 × 45.5 cm (20.9 × 17.9 in) and '
        '30 ho is 90.9 × 72.7 cm (35.8 × 28.6 in). F, P, M and S types in one chart. Free.')
attr = lambda t: html.escape(t, quote=True)


def build():
    s = open(KO, encoding='utf-8').read()

    def one(pat, new, flags=0):
        nonlocal s
        s, n = re.subn(pat, lambda m: new, s, count=1, flags=flags)
        assert n == 1, '못 찾음: ' + pat

    one(r'<html lang="ko">', '<html lang="en">')
    one(r'<title>.*?</title>', f'<title>{TITLE} | gallery MEOT</title>')
    for name, v in (('name="description"', DESC), ('property="og:title"', TITLE),
                    ('property="og:description"', 'Korean ho canvas sizes, 0 to 500, in cm and inches.'),
                    ('property="og:url"', URL + 'en/'), ('property="og:image"', URL + 'og-en.png')):
        one(rf'<meta {name} content="[^"]*">', f'<meta {name} content="{attr(v)}">')
    one(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{URL}en/">')
    one(r'<script>/\* 영어를 골라.*?</script>\n', '', re.S)

    # 화면 글: data-en(글자), data-en-html(태그 포함), 나머지는 속성
    s = re.sub(r'<(\w+)([^>]*) data-en(-html)?="([^"]*)"([^>]*)>.*?</\1>',
               lambda m: f'<{m[1]}{m[2]}{m[5]}>' + (html.unescape(m[4]) if m[3] else m[4]) + f'</{m[1]}>', s, flags=re.S)

    def tag(m):
        t = m[0]
        for src, dst in (('aria', 'aria-label'), ('tip', 'data-tip'), ('href', 'href'), ('dl', 'download')):
            v = re.search(rf' data-en-{src}="([^"]*)"', t)
            if v:
                t = t.replace(v[0], '')
                t = re.sub(rf'(?<= ){dst}="[^"]*"', lambda _: f'{dst}="{v[1]}"', t)
        return t
    s = re.sub(r'<[a-z][^>]* data-en-(?:aria|tip|href|dl)="[^>]*>', tag, s)
    s = s.replace('id="langBtn" type="button">EN', 'id="langBtn" type="button">KO')

    # 처음 온 사람도 이어서 영어로 보게
    s = re.sub(r'href="/((?:exhibition-simulator/|inroom/|artwork-pouch/)?)"', r'href="/\1?lang=en"', s)

    # 표·그림·한 줄 목록
    s = re.sub(r'(<th scope="row">\d+)호', r'\1', s)
    s = re.sub(r'(<text [^>]*>\d+)호</text>', r'\1 ho</text>', s)
    one(r'aria-label="키 170cm[^"]*"', 'aria-label="F type canvases (10 ho, 30 ho, 50 ho, 100 ho) next to a 170 cm person"')
    rows = {}
    for k, n, t in re.findall(r'data-k="(\w)" data-n="(\d+)">([\d.]+×[\d.]+)</button>', s):
        rows.setdefault(n, {})[k] = t
    inch = lambda t: ' × '.join(f'{float(x) / 2.54:.1f}' for x in t.split('×'))
    lis = []
    for n, r in rows.items():
        h, w = r['F'].split('×')
        rest = ', '.join(f'{k} {r[k]}' for k in 'PMS' if k in r)
        lis.append(f'<li><a href="#h{n}">{n} ho</a> canvas: {h} cm high × {w} cm wide (F type), or {inch(r["F"])} in.' + (f' {rest} cm.' if rest else '') + '</li>')
    one(r'<ul id="each">.*?</ul>', '<ul id="each">\n' + '\n'.join(lis) + '\n  </ul>', re.S)

    # 구조화 데이터: 질문은 화면 글에서 그대로
    faq = re.findall(r'<h3 class="q">(.*?)</h3>\s*<p class="note a">(.*?)</p>', s, re.S)
    assert len(faq) >= 5
    app = {'@context': 'https://schema.org', '@type': 'WebApplication', 'name': 'Korean Canvas Size Chart',
           'alternateName': ['Canvas Size Chart', 'Korean ho canvas sizes'], 'url': URL + 'en/', 'description': DESC,
           'applicationCategory': 'UtilitiesApplication', 'operatingSystem': 'Web browser', 'inLanguage': 'en',
           'isAccessibleForFree': True, 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'KRW'},
           'publisher': {'@id': 'https://gallerymeot.com/#org'}}
    qa = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': html.unescape(q), 'acceptedAnswer': {'@type': 'Answer', 'text': html.unescape(a)}} for q, a in faq]}
    blocks = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in (app, qa))
    one(r'(?:<script type="application/ld\+json">.*?</script>\n)+', blocks, re.S)

    # 남은 한국어가 있으면 멈춤(스크립트 안은 두 언어 공용이라 뺌)
    seen = re.sub(r'<script>.*?</script>|<style>.*?</style>|<!--.*?-->', '', s, flags=re.S)
    left = re.findall(r'[^<>"]*[가-힣][^<>"]*', seen)
    assert not left, f'한국어가 남음: {left[:5]}'
    assert 'data-en' not in seen
    return s


def same():
    return os.path.exists(EN) and open(EN, encoding='utf-8').read() == build()


if __name__ == '__main__':
    os.makedirs(os.path.dirname(EN), exist_ok=True)
    open(EN, 'w', encoding='utf-8', newline='').write(build())
    print('만듦: canvas-size/en/index.html')
