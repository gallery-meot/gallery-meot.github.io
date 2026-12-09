// Supabase Edge Function: welcome-mail
// 로그인한 사람이 처음 한 번만 가입 안내 메일을 받는다.
// - 로그인 페이지가 로그인 직후 이 함수를 부른다 (Authorization: Bearer <access_token>).
// - 보낸 시각은 app_metadata.welcome_sent_at 에 적는다. 이용자가 고칠 수 없는 칸이라 두 번 가지 않는다.
// - 안내 메일이라 광고 문구를 넣지 않는다. 홍보가 들어가면 수신 동의자에게만, 제목에 (광고)를 붙여야 한다.
// 필요한 비밀 값 (Supabase 대시보드 > Edge Functions > Secrets 에서 사용자가 직접 넣음):
//   RESEND_API_KEY  — Resend 에서 만든 키
// 자동으로 들어있는 값: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
// 배포할 때 "Verify JWT" 는 켜 둔다.

import { createClient } from "npm:@supabase/supabase-js@2";

const FROM = "gallery MEOT <hello@gallerymeot.com>";
const REPLY_TO = "studiomeotofficial@gmail.com";
const ORIGINS = ["https://gallerymeot.com", "http://localhost:8765"];

function cors(req: Request) {
  const o = req.headers.get("Origin") || "";
  return {
    "Access-Control-Allow-Origin": ORIGINS.includes(o) ? o : ORIGINS[0],
    "Access-Control-Allow-Headers": "authorization, content-type, apikey, x-client-info",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Vary": "Origin",
  };
}

const SUBJECT = "gallery MEOT에 오신 것을 환영해요";

const TEXT = `안녕하세요, gallery MEOT입니다.
가입해 주셔서 고마워요.

같은 계정으로 로그인하면 전시 시뮬레이터에서 만든 전시를 폰과 컴퓨터에서 이어서 볼 수 있어요.
판매노트, 인룸, 캔버스 호수 크기표, 작품 포장 파우치도 모두 무료로 쓸 수 있어요.
https://gallerymeot.com/

보관하는 것: 이메일 주소, 그리고 클라우드에 저장한 작업과 사진.
궁금한 점이나 탈퇴 요청은 이 메일에 답장해 주세요.

이 메일은 가입 안내로 한 번만 보내드려요.
gallery MEOT · studiomeotofficial@gmail.com
개인정보 처리방침 https://gallerymeot.com/privacy/`;

const HTML = `<!doctype html><html lang="ko"><body style="margin:0;background:#f4f4f0;font-family:-apple-system,'Apple SD Gothic Neo','Malgun Gothic',sans-serif;color:#151515">
<div style="max-width:520px;margin:0 auto;padding:32px 24px;line-height:1.7;font-size:15px">
<p style="margin:0 0 24px;font-weight:700;letter-spacing:.04em">GALLERY MEOT</p>
<p style="margin:0 0 16px">안녕하세요, gallery MEOT입니다.<br>가입해 주셔서 고마워요.</p>
<p style="margin:0 0 16px">같은 계정으로 로그인하면 <b>전시 시뮬레이터</b>에서 만든 전시를 폰과 컴퓨터에서 이어서 볼 수 있어요.<br>판매노트, 인룸, 캔버스 호수 크기표, 작품 포장 파우치도 모두 무료로 쓸 수 있어요.</p>
<p style="margin:0 0 24px"><a href="https://gallerymeot.com/" style="display:inline-block;background:#151515;color:#fff;text-decoration:none;font-weight:600;padding:11px 20px;border-radius:999px">도구 보러 가기</a></p>
<p style="margin:0 0 16px;font-size:14px;color:#5d5d5a">보관하는 것: 이메일 주소, 그리고 클라우드에 저장한 작업과 사진.<br>궁금한 점이나 탈퇴 요청은 이 메일에 답장해 주세요.</p>
<hr style="border:0;border-top:1px solid #e2e2dc;margin:24px 0">
<p style="margin:0;font-size:12.5px;color:#8c8c88">이 메일은 가입 안내로 한 번만 보내드려요.<br>gallery MEOT · studiomeotofficial@gmail.com · <a href="https://gallerymeot.com/privacy/" style="color:#8c8c88">개인정보 처리방침</a></p>
</div></body></html>`;

Deno.serve(async (req) => {
  const h = cors(req);
  if (req.method === "OPTIONS") return new Response(null, { headers: h });
  if (req.method !== "POST") return new Response("Method Not Allowed", { status: 405, headers: h });

  const jwt = (req.headers.get("Authorization") || "").replace(/^Bearer\s+/i, "");
  if (!jwt) return Response.json({ error: "missing_token" }, { status: 401, headers: h });

  const admin = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, {
    auth: { persistSession: false },
  });
  const { data: u, error } = await admin.auth.getUser(jwt);
  if (error || !u?.user) return Response.json({ error: "bad_token" }, { status: 401, headers: h });
  const user = u.user;
  if (!user.email) return Response.json({ skipped: "no_email" }, { headers: h });
  if (user.app_metadata?.welcome_sent_at) return Response.json({ skipped: "already_sent" }, { headers: h });

  // 먼저 적어 두고 보낸다 (동시에 두 번 불려도 한 번만 가도록). 실패하면 되돌린다.
  const now = new Date().toISOString();
  await admin.auth.admin.updateUserById(user.id, { app_metadata: { ...user.app_metadata, welcome_sent_at: now } });

  const r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { "Authorization": `Bearer ${Deno.env.get("RESEND_API_KEY")}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: FROM, to: [user.email], reply_to: REPLY_TO, subject: SUBJECT, html: HTML, text: TEXT }),
  });
  if (!r.ok) {
    await admin.auth.admin.updateUserById(user.id, { app_metadata: { ...user.app_metadata, welcome_sent_at: null } });
    return Response.json({ error: "send_failed", status: r.status }, { status: 502, headers: h });
  }
  return Response.json({ sent: true }, { headers: h });
});
