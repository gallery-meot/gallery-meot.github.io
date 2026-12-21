// Supabase Edge Function: welcome-mail
// 로그인한 사람이 처음 한 번만 가입 안내 메일을 받는다. 가입한 지 하루 안의 계정에만 보낸다.
// - 로그인 페이지가 로그인 직후 이 함수를 부른다 (Authorization: Bearer <access_token>).
// - 두 번 가지 않게 DB 표 mail_log(사용자+메일 종류 고유)에 먼저 자리를 잡고 보낸다. 보낸 시각은 app_metadata.welcome_sent_at 에도 적는다.
// - 안내 메일이라 광고 문구를 넣지 않는다. 홍보가 들어가면 수신 동의자에게만, 제목에 (광고)를 붙여야 한다.
// 필요한 비밀 값 (Supabase 대시보드 > Edge Functions > Secrets 에서 사용자가 직접 넣음):
//   RESEND_API_KEY  — Resend 에서 만든 키
// 자동으로 들어있는 값: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY
// 배포할 때 "Verify JWT" 는 켜 둔다.

import { createClient } from "npm:@supabase/supabase-js@2";

const FROM = "gallery MEOT <hello@gallerymeot.com>";
const REPLY_TO = "hello@gallerymeot.com";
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

const SUBJECT = "gallery MEOT에 오신 것을 환영합니다";

const TEXT = `가입해 주셔서 고맙습니다.

gallery MEOT는 작품을 벽에 걸어 보는 일부터 배치도를 뽑고 작품을 안전하게 싸는 일까지, 작가의 손이 가는 일을 조금 더 수월하게 만드는 도구를 만듭니다. 모든 도구는 무료입니다.

같은 계정으로 로그인하시면, 휴대폰에서 하던 작업을 컴퓨터에서 이어서 하실 수 있습니다.

도구 보러 가기: https://gallerymeot.com/?ref=welcome

작가에게 필요한 도구를 앞으로도 계속 만들어 가겠습니다.
바라시는 기능이 있으시면 이 메일로 회신해 주십시오. 직접 읽고 답장드립니다.

우리 모두가 MEOT쟁이가 되는 그날까지,
gallery MEOT 드림

---
보관하는 정보: 이메일 주소, gallery MEOT에 저장하신 작업과 사진
탈퇴는 로그인 후 내 페이지에서 하실 수 있습니다.
이 메일은 가입 안내로 한 번만 보내드립니다.
gallery MEOT · hello@gallerymeot.com
개인정보 처리방침 https://gallerymeot.com/privacy/`;

// 원본: mail/welcome/welcome.html ({{IMG}}, {{SIGN}} 채워 넣은 것). 로고·머리 그림은 gallerymeot.com/mail/welcome/ 에서 불러온다.
const HTML = `<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="supported-color-schemes" content="light">
<title>gallery MEOT에 오신 것을 환영합니다</title>
<style>
  @media (max-width:620px){
    .wrap{padding:0 !important}
    .card{border-radius:0 !important}
    .pad{padding-left:24px !important;padding-right:24px !important}
  }
</style>
</head>
<body style="margin:0;padding:0;background:#f4f4f0;-webkit-text-size-adjust:100%">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all">가입하신 계정으로 휴대폰과 컴퓨터에서 작업을 이어 가실 수 있습니다.&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#f4f4f0">
<tr><td class="wrap" align="center" style="padding:32px 16px">

<table role="presentation" class="card" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;background:#ffffff;border-radius:14px;font-family:-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic','맑은 고딕',sans-serif;color:#151515">

<tr><td class="pad" style="padding:36px 44px 8px">
  <a href="https://gallerymeot.com/?ref=welcome" style="text-decoration:none"><img src="https://gallerymeot.com/mail/welcome/logo.png" width="150" height="31" alt="gallery MEOT" style="display:block;border:0;width:150px;height:auto"></a>
</td></tr>

<tr><td style="padding:24px 0 0">
  <img src="https://gallerymeot.com/mail/welcome/hero.jpg" width="600" alt="벽에 나란히 걸린 액자 세 점" style="display:block;width:100%;max-width:600px;height:auto;border:0;background:#f6f6f2">
</td></tr>

<tr><td class="pad" style="padding:28px 44px 0;font-size:16px;line-height:1.8">
  <p style="margin:0 0 20px;font-size:21px;line-height:1.45;font-weight:700">가입해 주셔서 고맙습니다.</p>
  <p style="margin:0 0 18px">gallery MEOT는 작품을 벽에 걸어 보는 일부터 배치도를 뽑고 작품을 안전하게 싸는 일까지, 작가의 손이 가는 일을 조금 더 수월하게 만드는 도구를 만듭니다. 모든 도구는 무료입니다.</p>
  <p style="margin:0">같은 계정으로 로그인하시면, 휴대폰에서 하던 작업을 컴퓨터에서 이어서 하실 수 있습니다.</p>
</td></tr>

<tr><td class="pad" style="padding:28px 44px 0">
  <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
    <td style="background:#151515;border-radius:999px">
      <a href="https://gallerymeot.com/?ref=welcome" style="display:inline-block;padding:13px 28px;font-size:15px;font-weight:700;color:#ffffff;text-decoration:none">도구 보러 가기</a>
    </td>
  </tr></table>
</td></tr>

<tr><td class="pad" style="padding:32px 44px 0;font-size:16px;line-height:1.8">
  <p style="margin:0">작가에게 필요한 도구를 앞으로도 계속 만들어 가겠습니다.<br>바라시는 기능이 있으시면 이 메일로 회신해 주십시오. 직접 읽고 답장드립니다.</p>
</td></tr>

<tr><td class="pad" style="padding:28px 44px 40px;font-size:16px;line-height:1.8">
  <p style="margin:0">우리 모두가 MEOT쟁이가 되는 그날까지,<br><b>gallery MEOT 드림</b></p>
</td></tr>

</table>

<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;font-family:-apple-system,BlinkMacSystemFont,'Apple SD Gothic Neo','Malgun Gothic','맑은 고딕',sans-serif">
<tr><td class="pad" style="padding:22px 44px 8px;font-size:12.5px;line-height:1.7;color:#8c8c88">
  <p style="margin:0 0 8px">보관하는 정보: 이메일 주소, gallery MEOT에 저장하신 작업과 사진<br>탈퇴는 로그인 후 내 페이지에서 하실 수 있습니다.</p>
  <p style="margin:0">이 메일은 가입 안내로 한 번만 보내드립니다.<br>gallery MEOT · <a href="mailto:hello@gallerymeot.com" style="color:#8c8c88">hello@gallerymeot.com</a> · <a href="https://gallerymeot.com/privacy/" style="color:#8c8c88">개인정보 처리방침</a></p>
</td></tr>
</table>

</td></tr>
</table>
</body>
</html>`;

// 영어 화면에서 가입한 사람용 (계정 user_metadata.lang 또는 로그인 페이지가 보낸 lang 이 "en" 일 때). 원본: mail/welcome/welcome_en.html
const SUBJECT_EN = "Welcome to gallery MEOT";

const TEXT_EN = `Thank you for signing up.

gallery MEOT makes tools that take some of the hands-on work off artists, from trying works on a wall to printing an install plan and wrapping works safely. All our tools are free.

Log in with the same account, and you can continue on your computer what you started on your phone.

See the tools: https://gallerymeot.com/?ref=welcome

We will keep making the tools artists need.
If there is a feature you would like, just reply to this email. We read every reply and write back.

Until we all become MEOT people,
gallery MEOT

---
What we keep: your email address, and the work and photos you save on gallery MEOT.
You can delete your account from My page after logging in.
We send this email only once, when you sign up.
gallery MEOT · hello@gallerymeot.com
Privacy policy https://gallerymeot.com/privacy/en/`;

const HTML_EN = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light">
<meta name="supported-color-schemes" content="light">
<title>Welcome to gallery MEOT</title>
<style>
  @media (max-width:620px){
    .wrap{padding:0 !important}
    .card{border-radius:0 !important}
    .pad{padding-left:24px !important;padding-right:24px !important}
  }
</style>
</head>
<body style="margin:0;padding:0;background:#f4f4f0;-webkit-text-size-adjust:100%">
<div style="display:none;max-height:0;overflow:hidden;mso-hide:all">With your account, you can pick up your work on your phone or computer.&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;&#8199;&#847;</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#f4f4f0">
<tr><td class="wrap" align="center" style="padding:32px 16px">

<table role="presentation" class="card" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;background:#ffffff;border-radius:14px;font-family:-apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif;color:#151515">

<tr><td class="pad" style="padding:36px 44px 8px">
  <a href="https://gallerymeot.com/?ref=welcome" style="text-decoration:none"><img src="https://gallerymeot.com/mail/welcome/logo.png" width="150" height="31" alt="gallery MEOT" style="display:block;border:0;width:150px;height:auto"></a>
</td></tr>

<tr><td style="padding:24px 0 0">
  <img src="https://gallerymeot.com/mail/welcome/hero.jpg" width="600" alt="Three framed works hanging side by side on a wall" style="display:block;width:100%;max-width:600px;height:auto;border:0;background:#f6f6f2">
</td></tr>

<tr><td class="pad" style="padding:28px 44px 0;font-size:16px;line-height:1.8">
  <p style="margin:0 0 20px;font-size:21px;line-height:1.45;font-weight:700">Thank you for signing up.</p>
  <p style="margin:0 0 18px">gallery MEOT makes tools that take some of the hands-on work off artists, from trying works on a wall to printing an install plan and wrapping works safely. All our tools are free.</p>
  <p style="margin:0">Log in with the same account, and you can continue on your computer what you started on your phone.</p>
</td></tr>

<tr><td class="pad" style="padding:28px 44px 0">
  <table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>
    <td style="background:#151515;border-radius:999px">
      <a href="https://gallerymeot.com/?ref=welcome" style="display:inline-block;padding:13px 28px;font-size:15px;font-weight:700;color:#ffffff;text-decoration:none">See the tools</a>
    </td>
  </tr></table>
</td></tr>

<tr><td class="pad" style="padding:32px 44px 0;font-size:16px;line-height:1.8">
  <p style="margin:0">We will keep making the tools artists need.<br>If there is a feature you would like, just reply to this email. We read every reply and write back.</p>
</td></tr>

<tr><td class="pad" style="padding:28px 44px 40px;font-size:16px;line-height:1.8">
  <p style="margin:0">Until we all become MEOT people,<br><b>gallery MEOT</b></p>
</td></tr>

</table>

<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;font-family:-apple-system,BlinkMacSystemFont,Helvetica,Arial,sans-serif">
<tr><td class="pad" style="padding:22px 44px 8px;font-size:12.5px;line-height:1.7;color:#8c8c88">
  <p style="margin:0 0 8px">What we keep: your email address, and the work and photos you save on gallery MEOT.<br>You can delete your account from My page after logging in.</p>
  <p style="margin:0">We send this email only once, when you sign up.<br>gallery MEOT · <a href="mailto:hello@gallerymeot.com" style="color:#8c8c88">hello@gallerymeot.com</a> · <a href="https://gallerymeot.com/privacy/en/" style="color:#8c8c88">Privacy policy</a></p>
</td></tr>
</table>

</td></tr>
</table>
</body>
</html>`;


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
  // 메일 언어: 로그인 페이지가 보낸 값 → 계정에 적힌 값 → 한국어
  let lang = "";
  try { const body = await req.json(); if (body && typeof body.lang === "string") lang = body.lang; } catch (_e) { /* 본문 없음 */ }
  if (lang !== "en" && lang !== "ko") lang = user.user_metadata?.lang === "en" ? "en" : "ko";
  const EN = lang === "en";
  if (!user.email) return Response.json({ skipped: "no_email" }, { headers: h });
  if (user.app_metadata?.welcome_sent_at) return Response.json({ skipped: "already_sent" }, { headers: h });
  if (user.app_metadata?.welcome_skipped_at) return Response.json({ skipped: "old_account" }, { headers: h });

  // 가입한 지 하루가 넘은 계정(함수를 올리기 전에 가입한 기존 회원 등)에는 보내지 않고, 건너뛴 것으로 적어 둔다.
  const age = Date.now() - new Date(user.created_at).getTime();
  if (!(age < 24 * 60 * 60 * 1000)) {
    await admin.auth.admin.updateUserById(user.id, { app_metadata: { ...user.app_metadata, welcome_skipped_at: new Date().toISOString() } });
    return Response.json({ skipped: "old_account" }, { headers: h });
  }

  // 발송 기록 표(mail_log)에 자리를 먼저 잡은 요청만 보낸다. 사용자+메일 종류가 고유라 동시에 두 번 불려도 한 번만 잡힌다.
  // 실패했던 것, 또는 10분 넘게 '보내는 중'으로 멈춘 것(응답을 못 받은 경우)만 다시 잡을 수 있다.
  // 다시 보낼 때도 Resend 멱등 키가 같아 24시간 안에는 메일이 한 통만 나간다.
  const KIND = "welcome";
  const claim = await admin.from("mail_log").insert({ user_id: user.id, kind: KIND }).select("kind");
  if (claim.error) {
    if (claim.error.code !== "23505") return Response.json({ error: "log_failed" }, { status: 500, headers: h });
    const stale = new Date(Date.now() - 10 * 60 * 1000).toISOString();
    const again = await admin.from("mail_log")
      .update({ status: "sending", created_at: new Date().toISOString() })
      .eq("user_id", user.id).eq("kind", KIND)
      .or(`status.eq.failed,and(status.eq.sending,created_at.lt."${stale}")`)
      .select("kind");
    if (again.error) return Response.json({ error: "log_failed" }, { status: 500, headers: h });
    if (!again.data?.length) return Response.json({ skipped: "already_sent" }, { headers: h });
  }

  let r: Response;
  try {
    r = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${Deno.env.get("RESEND_API_KEY")}`,
        "Content-Type": "application/json",
        "Idempotency-Key": `${KIND}/${user.id}`,
      },
      body: JSON.stringify({ from: FROM, to: [user.email], reply_to: REPLY_TO, subject: EN ? SUBJECT_EN : SUBJECT, html: EN ? HTML_EN : HTML, text: EN ? TEXT_EN : TEXT }),
    });
  } catch (_e) {
    // 보냈는지 알 수 없음: '보내는 중'으로 둔다. 10분 뒤 다시 불리면 같은 멱등 키로 다시 시도한다.
    return Response.json({ error: "send_unknown" }, { status: 502, headers: h });
  }
  if (!r.ok) {
    await admin.from("mail_log").update({ status: "failed" }).eq("user_id", user.id).eq("kind", KIND);
    return Response.json({ error: "send_failed", status: r.status }, { status: 502, headers: h });
  }
  const now = new Date().toISOString();
  await admin.from("mail_log").update({ status: "sent", sent_at: now }).eq("user_id", user.id).eq("kind", KIND);
  // 예전 방식 표시도 남긴다(이 함수를 되돌려도 두 번 가지 않게).
  await admin.auth.admin.updateUserById(user.id, { app_metadata: { ...user.app_metadata, welcome_sent_at: now } });
  return Response.json({ sent: true }, { headers: h });
});
