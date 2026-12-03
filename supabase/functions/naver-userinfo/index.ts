// Supabase Edge Function: naver-userinfo
// 네이버 회원 프로필 응답({resultcode, response:{id,email,...}})을
// Supabase Custom OAuth Provider가 읽는 표준 형태(sub, email ...)로 펼쳐 준다.
// 배포할 때 "Verify JWT"는 꺼야 한다 (네이버 토큰이 들어오기 때문).

Deno.serve(async (req) => {
  if (req.method !== "GET" && req.method !== "POST") {
    return new Response("Method Not Allowed", { status: 405 });
  }
  const auth = req.headers.get("Authorization") || "";
  if (!/^Bearer\s+\S+$/i.test(auth)) {
    return Response.json({ error: "missing_token" }, { status: 401 });
  }

  const r = await fetch("https://openapi.naver.com/v1/nid/me", {
    headers: { Authorization: auth },
  });
  const j = await r.json().catch(() => null);
  if (!r.ok || !j || j.resultcode !== "00" || !j.response?.id) {
    return Response.json(
      { error: "naver_userinfo_failed", status: r.status, message: j?.message },
      { status: r.ok ? 502 : r.status },
    );
  }

  const p = j.response;
  const name = p.name || p.nickname || undefined;
  return Response.json({
    sub: String(p.id),
    id: String(p.id),
    email: p.email || undefined,
    email_verified: !!p.email,
    name,
    nickname: p.nickname || undefined,
    picture: p.profile_image || undefined,
    avatar_url: p.profile_image || undefined,
  });
});
