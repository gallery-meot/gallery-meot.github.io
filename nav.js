/* gallery MEOT 위쪽 메뉴 (공통 파일). 머리줄 바로 다음에 불러온다.
   로그인한 사람에게는 'Log in' 대신 'Settings'를 보여 준다. 로그인 정보는 있는지만 보고 읽거나 보내지 않는다.
   쓰는 곳: 첫 화면, 소개, 연락, 로그인, 설정, 이용약관, 개인정보 처리방침, 404 */
(() => {
  let s = null; try { s = JSON.parse(localStorage.getItem('meot_session')); } catch (e) {}
  const a = document.getElementById('acct');
  if (!a || !s || !s.refresh_token) return;
  a.textContent = 'Settings'; a.href = '/my/';
  if (a.hasAttribute('data-en-aria')) { a.setAttribute('aria-label', 'Settings, 설정'); a.dataset.enAria = 'Settings'; }
})();
