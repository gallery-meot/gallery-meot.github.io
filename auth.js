/* gallery MEOT 로그인 정보 (공통 파일)
   /login/ 이 localStorage 'meot_session'에 둔 토큰을 읽고, 만료가 가까우면 한 곳에서 갱신한다.
   - 여러 탭이 동시에 갱신하지 않도록 브라우저 잠금(navigator.locks)을 쓴다. 다른 탭이 먼저 갱신했으면 그 값을 쓴다.
   - 인터넷이 끊겨 갱신하지 못했을 때는 로그인 정보를 지우지 않는다. 서버가 토큰을 거절했을 때(400·401)만 지운다.
   쓰는 곳: 첫 화면, /login/, /my/, 전시 시뮬레이터 */
(() => {
  const SB = 'https://kokvgluncbendavrhomq.supabase.co';
  const KEY = 'sb_publishable_g8DCdzbS5ox3SYZjvWB9vw_BKm8p2WG';
  const SKEY = 'meot_session';
  const now = () => Math.floor(Date.now() / 1000);

  const load = () => {
    try {
      const s = JSON.parse(localStorage.getItem(SKEY));
      return s && typeof s.refresh_token === 'string' && s.refresh_token ? s : null;
    } catch (e) { return null; }
  };
  const save = s => { try { localStorage.setItem(SKEY, JSON.stringify(s)); } catch (e) {} };
  const clear = () => { try { localStorage.removeItem(SKEY); } catch (e) {} };
  const pack = j => ({
    access_token: j.access_token,
    refresh_token: j.refresh_token,
    expires_at: j.expires_at || now() + (j.expires_in || 3600)
  });
  const fresh = s => !!(s && s.access_token && s.expires_at && s.expires_at - 60 > now());

  async function refresh(old) {
    const run = async () => {
      const cur = load();
      if (!cur) return null;
      if (cur.refresh_token !== old.refresh_token && fresh(cur)) return cur;   // 다른 탭이 이미 갱신함
      let r;
      try {
        r = await fetch(SB + '/auth/v1/token?grant_type=refresh_token', {
          method: 'POST',
          headers: { apikey: KEY, 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: cur.refresh_token })
        });
      } catch (e) { return null; }                                            // 인터넷 끊김: 지우지 않음
      if (!r.ok) {
        if (r.status === 400 || r.status === 401) {
          const again = load();
          if (again && again.refresh_token === cur.refresh_token) clear();     // 그사이 다른 탭이 새로 받았으면 두기
        }
        return null;
      }
      let j = null;
      try { j = await r.json(); } catch (e) {}
      if (!j || !j.access_token || !j.refresh_token) return null;
      const s = pack(j);
      save(s);
      return s;
    };
    if (navigator.locks && navigator.locks.request) return navigator.locks.request('meot-auth-refresh', run);
    return run();
  }

  let inflight = null;
  async function session() {
    const s = load();
    if (!s) return null;
    if (fresh(s)) return s;
    if (!inflight) inflight = refresh(s).finally(() => { inflight = null; });
    return inflight;
  }

  window.MEOT_AUTH = Object.freeze({ SB, KEY, SKEY, load, save, clear, pack, session });
})();
