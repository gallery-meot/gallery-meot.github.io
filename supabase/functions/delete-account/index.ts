// Supabase Edge Function: delete-account
// '내 페이지(/my/) > 탈퇴하기'에서 부른다 (Authorization: Bearer <access_token>).
// 지우는 것: 클라우드에 저장한 전시 사진(exhibition-images/<uid>/...), 전시 기록(exhibitions), 계정(auth.users).
// 이 기기의 브라우저에만 저장된 작업은 여기서 지울 수 없다(화면에서 따로 안내).
// 자동으로 들어있는 값: SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY. 배포할 때 "Verify JWT"는 켠다.

import { createClient } from "npm:@supabase/supabase-js@2";

const BUCKET = "exhibition-images";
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

// 폴더 아래 파일 경로를 모두 모은다 (Storage list는 한 단계씩만 보여 준다).
async function listAll(admin: any, prefix: string): Promise<string[]> {
  const out: string[] = [];
  for (let offset = 0; ; offset += 1000) {
    const { data, error } = await admin.storage.from(BUCKET).list(prefix, { limit: 1000, offset });
    if (error) throw error;
    if (!data?.length) break;
    for (const it of data) {
      const p = `${prefix}/${it.name}`;
      if (it.id === null) out.push(...await listAll(admin, p)); // 폴더
      else out.push(p);
    }
    if (data.length < 1000) break;
  }
  return out;
}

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
  const uid = u.user.id;

  try {
    const files = await listAll(admin, uid);
    for (let i = 0; i < files.length; i += 100) {
      const { error: e } = await admin.storage.from(BUCKET).remove(files.slice(i, i + 100));
      if (e) throw e;
    }
    // 전시 기록은 본인 로그인으로 지운다 (테이블 권한이 authenticated에만 있고, 본인 행만 지우는 규칙이 있음)
    const key = req.headers.get("apikey") || Deno.env.get("SUPABASE_ANON_KEY")!;
    const asUser = createClient(Deno.env.get("SUPABASE_URL")!, key, {
      auth: { persistSession: false },
      global: { headers: { Authorization: `Bearer ${jwt}` } },
    });
    const { error: e2 } = await asUser.from("exhibitions").delete().eq("user_id", uid);
    if (e2) throw e2;
    const { error: e3 } = await admin.auth.admin.deleteUser(uid);
    if (e3) throw e3;
  } catch (e) {
    console.error("delete-account failed", uid, e);
    return Response.json({ error: "delete_failed" }, { status: 500, headers: h });
  }
  return Response.json({ deleted: true }, { headers: h });
});
