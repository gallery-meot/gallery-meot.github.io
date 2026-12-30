"""작품 캡션: 값이 틀리거나 작품이 사라지지 않는지 (12/30 점검에서 나온 것들)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import ok, errs, B, OUT, done, PHONE, launch
from playwright.sync_api import sync_playwright
U = B + 'caption/'
SEED = "(a)=>{S.works=a.map(x=>({...blank(),...x}));S.artist='멋쟁이';main();saveNow()}"
SAVED = "JSON.parse(localStorage.meot_caption_v1).works.map(o=>o.t)"
with sync_playwright() as p:
    b = launch(p)
    def new(seed=None):
        c = b.new_context(**PHONE, accept_downloads=True); g = c.new_page(); g.set_default_timeout(6000)
        g.on('pageerror', lambda e: errs.append(str(e))); g.on('console', lambda m: m.type == 'error' and errs.append(m.text))
        g.goto(U); g.wait_for_timeout(400)
        if seed: g.evaluate(SEED, seed)
        return c, g
    cap = lambda g, i=0: g.evaluate(f'capAlt(S.works[{i}])')
    c, g = new([{'t': '가', 'c': 'krw'}])
    for v, want in (('120만원', '1,200,000원'), ('1.2억', '120,000,000원'), ('120만5천', '1,205,000원'), ('1200000', '1,200,000원'), ('$1,200.50', '$1,200.50')):
        g.click('.cp'); g.fill('#i-p', ''); g.click('#i-p'); g.keyboard.type(v); g.click('#nextBtn'); ok(cap(g).endswith(want), f'가격 {v} → {cap(g)}')
    g.click('.cp'); g.click('[data-c=krw]'); g.fill('#i-p', '백만원'); g.click('#nextBtn'); ok(g.is_visible('#editLayer') and '읽지 못했' in g.inner_text('#m-p'), '못 읽는 가격이면 멈춤')
    g.fill('#i-p', ''); g.click('#i-p'); g.keyboard.type('120'); ok('120만' in g.inner_text('#m-p'), '120원이면 물어봄: ' + g.inner_text('#m-p')); g.screenshot(path=os.path.join(OUT, 'safe_price.png'))
    # 크기
    g.fill('#i-h', '90x120'); g.click('#i-t'); ok(g.input_value('#i-h') == '90' and g.input_value('#i-w') == '120', '90x120을 두 칸으로 나눔')
    g.fill('#i-h', '10호'); g.click('#nextBtn'); ok(g.is_visible('#editLayer') and '직접 쓰기' in g.inner_text('#m-hw'), '10호면 멈추고 알려 줌')
    g.fill('#i-h', '22.75'); g.click('#nextBtn'); ok('22.75 × 120 cm' in cap(g), '소수 둘째 자리 그대로')
    g.click('.cp'); g.fill('#i-w', ''); g.click('#editLayer .xbtn'); ok('크기' in g.inner_text('#grid .err'), '크기가 빠지면 목록에 알림'); ok(g.evaluate("document.activeElement.className") == 'cp', '닫으면 보던 캡션으로')
    g.click('#mainBtn'); ok('덜 적은' in g.inner_text('#overT'), '받기 창에도 알림'); g.click('#dlLayer .xbtn')
    # 캡션 크기
    g.click('#fmtBtn'); g.evaluate("document.querySelectorAll('#fmtLayer details').forEach(d=>d.open=true)"); g.click('[data-z=c]'); g.fill('#cw', '50'); g.click('#fmtLayer .two [data-close]'); ok(g.is_visible('#fmtLayer'), '잘못된 캡션 크기면 멈춤')
    g.fill('#cw', '12,5'); g.click('#fmtLayer .two [data-close]'); ok(g.is_hidden('#fmtLayer') and g.evaluate('cs()[0]') == 125, '쉼표 소수')
    g.click('#fmtBtn'); g.click('[data-pre=solo]'); g.evaluate("S.fmt.artist=true;fmt()"); ok(g.evaluate("shown().slice(0,2).join()") == 'artist,title', '개인전에 작가명을 켜도 맨 위'); c.close()
    # 두 탭
    c, g = new([{'t': '가', 'id': 'n1'}, {'t': '나', 'id': 'n2'}]); h = c.new_page(); h.goto(U); h.wait_for_timeout(400)
    h.evaluate("S.works.push({...blank(),t:'다'});S.works[0].m='유화';main();saveNow()"); g.wait_for_timeout(300)
    g.evaluate("S.works[0].y='2026';S.fmt.price=false;main();saveNow()"); h.wait_for_timeout(300)
    ok(g.evaluate(SAVED) == ['가', '나', '다'] and h.evaluate("S.works[0].m+S.works[0].y+S.fmt.price") == '유화2026false', '두 탭에서 고친 것이 모두 남음')
    h.evaluate("S.works.splice(1,1);main();saveNow()"); g.wait_for_timeout(300); g.evaluate("S.works[0].y='2025';main();saveNow()"); ok(g.evaluate(SAVED) == ['가', '다'], '한쪽에서 뺀 것은 되살아나지 않음')
    g.click('.cp'); h.evaluate("S.works.push({...blank(),t:'라'});main();saveNow()"); g.wait_for_timeout(300); g.fill('#i-t', '가가'); g.click('#nextBtn'); g.click('#editLayer .xbtn'); g.wait_for_timeout(500); ok(h.evaluate(SAVED) == ['가가', '다', '라'], '고치는 중에 다른 탭이 저장해도 남음'); c.close()
    # 가져오기
    c, g = new(); g.evaluate("()=>{take([1,2,3].map(i=>item('sim','p|a'+i,{})));close_()}"); ok(g.locator('#grid .cp').count() == 3 and '비어' in g.inner_text('#grid .err >> nth=0'), '제목·크기 없는 작품도 들어옴')
    g.click('#mainBtn'); ok(g.is_visible('#editLayer'), '빈 캡션뿐이면 받기 대신 적기'); g.keyboard.press('Escape')
    r = g.evaluate("""()=>{const mk=(sv,x)=>({...blank(),...sv,...x,src:{k:'sim',id:'p|x'},sv:{t:'가',y:'',m:'',h:'50',w:'60',p:'1000000',c:'krw',ed:''}}),b={t:'가',h:'50',w:'60',p:'1000000',c:'krw'};
      S.works=[mk(b,{w:'62'})];let z=pull([['sim',[item('sim','p|x',{t:'가',h:'45',w:'55',...money('1,500,000원 (액자 포함)')})]]]);const a=[S.works[0].h+'x'+S.works[0].w,S.works[0].p];z.undo();a.push(S.works[0].p);
      S.works=[mk(b,{})];pull([['sim',[item('sim','q|x',{t:'가',h:'50',w:'60',...money('비매')})]]]);a.push(S.works[0].p);return a}""")
    ok(r == ['50x62', '1500000', '1000000', '1000000'], f'크기는 한 쌍으로, 가격은 못 읽으면 그대로 {r}')
    g.evaluate("clearTimeout(saveT);saveT=0"); c.close()
    # 예시
    c, g = new(); g.click('#demoBtn'); g.wait_for_timeout(300)
    LY = "[...document.querySelectorAll('#grid .chk span')].map(x=>x.textContent).join()"
    ok(g.evaluate(LY) == '기본,구분선,왼쪽 정렬,개인전' and '멋쟁이' not in g.get_attribute('#grid li:nth-child(4) canvas', 'aria-label') and g.evaluate('S.fmt.align+S.fmt.line') == 'splitfalse', '예시는 배치 네 가지를 하나씩')
    g.click('#fmtBtn'); g.wait_for_timeout(200); g.click('#fmtLayer .xbtn'); ok(g.evaluate(LY).startswith('기본,구분선'), '모양 바꾸기를 열었다 닫아도 그대로')
    g.click('#fmtBtn'); g.click('[data-pre=base]'); g.click('#fmtLayer .xbtn'); ok(g.evaluate(LY) == '예시 작품 1,예시 작품 2,예시 작품 3,예시 작품 4' and '멋쟁이' in g.get_attribute('#grid li:nth-child(4) canvas', 'aria-label'), '배치를 고르면 모두 그 모양')
    for _ in range(4): g.click('#grid .cp >> nth=0'); g.click('#delBtn')
    ok(g.evaluate('S.demo') is False and g.locator('#toast.on').count() == 0, '예시를 다 빼면 예시가 끝남'); c.close()
    # 되돌리기
    c, g = new([{'t': '가'}, {'t': '나'}]); g.click('.cp >> nth=0'); g.click('#delBtn'); g.evaluate("S.works.push({...blank(),t:'다'});main()"); g.click('#toast button'); ok(g.evaluate("S.works.map(o=>o.t).join()") == '가,나,다', '되돌려도 그사이 넣은 작품이 남음')
    g.click('#mainBtn'); n = []; g.on('download', lambda d: n.append(d)); [(g.click('#dlJpg:not([disabled])'), g.wait_for_timeout(700)) for _ in range(3)]; ok([d.suggested_filename[:5] for d in n] == ['캡션_01', '캡션_02', '캡션_03'], f'폰: 세 번 누르면 세 장, 번호 붙임 {len(n)}')
    pc = b.new_context(viewport={'width': 1280, 'height': 800}, accept_downloads=True); q = pc.new_page(); q.on('pageerror', lambda e: errs.append(str(e))); q.goto(U); q.wait_for_timeout(300); q.evaluate(SEED, [{'t': '가'}, {'t': '나'}, {'t': '다'}]); q.click('#mainBtn'); m = []; q.on('download', lambda d: m.append(d.suggested_filename)); q.click('#dlJpg'); q.click('#dlJpg', force=True); q.wait_for_timeout(2500); ok(m == ['캡션_01_가.jpg', '캡션_02_나.jpg', '캡션_03_다.jpg'], f'PC: 한 번에 모두, 두 번 눌러도 한 벌 {len(m)}'); pc.close()
    ok(list(open(n[0].path(), 'rb').read()[13:18]) == [1, 1, 44, 1, 44], '이미지에 300dpi'); r = g.evaluate("(()=>{const t=document.querySelector('#toast').getBoundingClientRect();return [...document.querySelectorAll('#dlLayer .sh-btns button')].filter(b=>b.offsetParent).every(b=>b.getBoundingClientRect().top>t.bottom)})()"); ok(r, '알림이 받기 버튼을 안 가림'); c.close()
    # 한 점 더 · 순서 · 인쇄 방법 · 공유하기
    c = b.new_context(**PHONE, accept_downloads=True); c.add_init_script("navigator.canShare=()=>true;navigator.share=async d=>{window.__f=d.files[0]}")
    g = c.new_page(); g.set_default_timeout(6000); g.on('pageerror', lambda e: errs.append(str(e))); g.goto(U); g.wait_for_timeout(400); g.evaluate(SEED, [{'t': '가', 'm': '유화', 'y': '2024'}])
    g.click('.cp'); g.click('#moreOne'); ok(g.evaluate("S.works[1].m+S.works[1].y+document.activeElement.id") == '유화2024i-t', '한 점 더: 재료·연도를 이어받음')
    ok(g.inner_text('#moreOne') == '새 캡션 추가하기', '버튼 문구')
    g.click('#moreOne'); ok(g.evaluate('S.works.length') == 2, '작품명이 비면 늘어나지 않음'); g.fill('#i-t', '나'); g.click('#moreOne'); g.click('#editLayer .xbtn'); g.wait_for_timeout(500); ok(g.evaluate(SAVED) == ['가', '나'], '적지 않고 닫으면 남지 않음')
    g.click('#nextOne'); ok(g.evaluate("S.works.length+S.works[2].m+document.activeElement.id") == '3유화i-t', '빈 캡션 자리를 누르면 바로 이어서 적음'); g.click('#editLayer .xbtn'); ok(g.locator('#grid .cp').count() == 2 and g.inner_text('#subBtn') == '작품 추가', '적지 않고 닫으면 그대로')
    g.click('#ordBtn'); g.click('[data-sq="0,1"]'); g.click('#seqLayer .two button'); g.wait_for_timeout(500); g.reload(); g.wait_for_timeout(300); ok(g.evaluate(SAVED) == ['나', '가'] and '나' in g.inner_text('#grid li >> nth=0'), '바꾼 순서가 남음')
    g.click('#mainBtn'); ok(g.inner_text('#dlShare') == '공유하기', '폰에 공유하기'); g.click('#dlShare'); g.wait_for_timeout(300); ok(g.evaluate("__f.name+(__f.size>1000)") == '작품캡션.pdftrue' and g.is_visible('#after'), '공유하면 PDF가 가고 인쇄 방법이 나옴'); c.close()
    # 폰: 이미지는 한 번 누를 때 한 장씩
    c = b.new_context(**PHONE, accept_downloads=True); g = c.new_page(); g.set_default_timeout(8000); g.on('pageerror', lambda e: errs.append(str(e))); g.goto(U); g.wait_for_timeout(300); g.evaluate(SEED, [{'t': '가'}, {'t': '나'}]); g.click('#mainBtn'); n = []; g.on('download', lambda d: n.append(d.suggested_filename))
    g.click('#dlJpg'); g.wait_for_selector('#dlJpg:has-text("(2/2)"):not([disabled])'); g.wait_for_timeout(600); ok(len(n) == 1 and '2장 중 1장' in g.inner_text('#toast'), f'폰: 한 번에 한 장 {n}')
    g.screenshot(path=os.path.join(os.environ.get('CHECK_OUT', '.'), 'jpgstep.png'))
    g.click('#dlJpg'); g.wait_for_selector('#dlJpg:has-text("작품별 이미지")'); g.wait_for_timeout(600); ok(n == ['캡션_01_가.jpg', '캡션_02_나.jpg'], f'폰: 다시 누르면 다음 장 {n}')
    g.click('#dlJpg'); g.wait_for_selector('#dlJpg:has-text("(2/2)"):not([disabled])'); g.click('#dlLayer .xbtn'); g.click('#mainBtn'); ok('작품별 이미지' in g.inner_text('#dlJpg'), '폰: 닫았다 열면 처음부터'); c.close()
    # 공유가 안 되는 폰: PDF → 이미지 → PDF 저장
    BAD = {'오류': "d=>Promise.reject(new DOMException('x','NotAllowedError'))", '바로 끝남': "d=>Promise.reject(new DOMException('x','AbortError'))", '아무 일 없음': 'd=>new Promise(()=>{})'}
    for why, js in BAD.items():
        c = b.new_context(**PHONE, accept_downloads=True); c.add_init_script("navigator.canShare=()=>true;window.__n=[];navigator.share=d=>{__n.push(d.files.map(f=>f.name).join());return d.files[0].type==='application/pdf'?(%s)(d):window.__all?Promise.reject(new DOMException('x','NotAllowedError')):Promise.resolve()}" % js)
        g = c.new_page(); g.set_default_timeout(6000); g.on('pageerror', lambda e: errs.append(str(e))); g.goto(U); g.wait_for_timeout(300); g.evaluate(SEED, [{'t': '가'}]); g.click('#mainBtn'); g.click('#dlShare')
        g.wait_for_selector('#dlShare:has-text("이미지로")'); g.click('#dlShare'); g.wait_for_timeout(300); ok(g.evaluate('__n') == ['작품캡션.pdf', '작품캡션_1.jpg'], f'PDF 공유가 안 되면({why}) 이미지로')
        if why == '오류':
            g.evaluate('__all=1')
            with g.expect_download() as d: g.click('#dlShare:not([disabled])')
            ok(d.value.suggested_filename == '작품캡션.pdf' and '저장됨' in g.inner_text('#toast'), '이미지도 안 되면 PDF로 저장')
        c.close()
    c = b.new_context(**PHONE); c.add_init_script("navigator.canShare=()=>true;navigator.share=d=>new Promise((a,b)=>setTimeout(()=>b(new DOMException('x','AbortError')),900))"); g = c.new_page(); g.goto(U); g.wait_for_timeout(300); g.evaluate(SEED, [{'t': '가'}]); g.click('#mainBtn'); g.click('#dlShare'); g.wait_for_timeout(1300); ok(g.inner_text('#dlShare') == '공유하기' and g.locator('#toast.on').count() == 0, '직접 취소하면 그대로'); c.close()
    # 저장값이 깨졌을 때, 작가명 지우기, 영어 화면
    c, g = new(); g.evaluate("localStorage.meot_caption_v1='{깨짐'"); g.reload(); g.wait_for_timeout(400); ok(g.evaluate("localStorage.meot_caption_v1_bad") == '{깨짐', '깨진 저장값을 따로 남김')
    g.evaluate("localStorage.meot_artist=JSON.stringify({n:'멋쟁이'});localStorage.removeItem('meot_caption_v1')"); g.reload(); g.click('[data-s=artist]'); g.fill('#i-artist', ''); g.click('#editLayer .xbtn'); g.wait_for_timeout(500); g.reload(); g.wait_for_timeout(300); ok(g.evaluate('S.artist') == '', '지운 작가명이 되살아나지 않음')
    g.evaluate(SEED, [{'t': '여름', 'te': 'Summer', 'p': '1200000', 'c': 'krw'}]); g.evaluate("S.fmt.en=true;S.fmt.br=true;main();saveNow()"); k = cap(g); g.goto(U + '?lang=en'); g.wait_for_timeout(300); ok(g.inner_text('#langBtn') == 'KO' and cap(g) == k, '영어 화면에서도 캡션 글이 같음 ' + cap(g))
    g.click('#langBtn'); g.wait_for_timeout(500); ok(g.inner_text('#langBtn') == 'EN' and 'lang' not in g.url, '한국어로 돌아옴')
    g.set_viewport_size({'width': 320, 'height': 700}); g.goto(U + '?lang=en'); g.evaluate("st('Saved')"); ok(g.evaluate('document.documentElement.scrollWidth') <= 320, '320 영어 안 넘침'); c.close(); b.close()
done()
