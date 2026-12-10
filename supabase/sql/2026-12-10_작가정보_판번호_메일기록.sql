-- 2026-12-10 DB 변경 세 가지 (Supabase 서울 프로젝트 > SQL Editor에 통째로 붙여 넣고 Run)
-- 1) 작가 정보 표      : 내 작가 이름을 계정에 보관한다. 본인만 읽고 쓴다.
-- 2) 전시 판 번호 칸   : 전시를 고칠 때마다 번호가 1씩 오른다. 두 기기 덮어쓰기를 막는 데 쓴다.
-- 3) 메일 발송 기록 표 : 가입 메일 같은 안내 메일이 두 번 가지 않게 자리를 먼저 잡는다. 서버 함수만 쓴다.
--
-- 지금 사이트 코드는 이 변경 뒤에도 그대로 돈다(새 칸·새 표를 아직 안 쓴다).
-- 기존 데이터는 지우거나 바꾸지 않는다. 전시는 모두 판 번호 1로 시작한다.
-- 한 번에 전부 되거나 전부 안 되도록 묶었다(begin ~ commit).

begin;

-- ─────────────────────────────────────────────
-- 1) 작가 정보
-- ─────────────────────────────────────────────
create table if not exists public.artist_profiles (
  user_id     uuid primary key default auth.uid() references auth.users(id) on delete cascade,
  artist_name text not null default '' check (char_length(artist_name) <= 100),
  updated_at  timestamptz not null default now()
);

create or replace function public.artist_profiles_touch() returns trigger
language plpgsql set search_path = '' as $$
begin new.updated_at := now(); return new; end $$;

drop trigger if exists artist_profiles_touch on public.artist_profiles;
create trigger artist_profiles_touch before update on public.artist_profiles
for each row execute function public.artist_profiles_touch();

alter table public.artist_profiles enable row level security;
revoke all on public.artist_profiles from anon;
grant select, insert, update, delete on public.artist_profiles to authenticated;

drop policy if exists "own profile select" on public.artist_profiles;
drop policy if exists "own profile insert" on public.artist_profiles;
drop policy if exists "own profile update" on public.artist_profiles;
drop policy if exists "own profile delete" on public.artist_profiles;
create policy "own profile select" on public.artist_profiles for select to authenticated using ((select auth.uid()) = user_id);
create policy "own profile insert" on public.artist_profiles for insert to authenticated with check ((select auth.uid()) = user_id);
create policy "own profile update" on public.artist_profiles for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "own profile delete" on public.artist_profiles for delete to authenticated using ((select auth.uid()) = user_id);

-- ─────────────────────────────────────────────
-- 2) 전시 판 번호 (SAVE02)
--    고칠 때마다 서버가 직접 1을 더한다. 브라우저가 보낸 값은 무시한다.
-- ─────────────────────────────────────────────
alter table public.exhibitions add column if not exists rev bigint not null default 1;

create or replace function public.exhibitions_touch() returns trigger
language plpgsql set search_path = '' as $$
begin
  new.updated_at := now();
  new.rev := old.rev + 1;
  return new;
end $$;

-- 새로 만들 때도 브라우저가 보낸 판 번호는 쓰지 않고 1로 시작한다.
create or replace function public.exhibitions_rev_start() returns trigger
language plpgsql set search_path = '' as $$
begin new.rev := 1; return new; end $$;

drop trigger if exists exhibitions_rev_start on public.exhibitions;
create trigger exhibitions_rev_start before insert on public.exhibitions
for each row execute function public.exhibitions_rev_start();

-- ─────────────────────────────────────────────
-- 3) 메일 발송 기록 (MAIL01)
--    사용자 한 명 + 메일 종류 하나에 한 줄. 서버 함수(service_role)만 읽고 쓴다.
--    로그인 사용자·비로그인 사용자는 볼 수도 쓸 수도 없다.
-- ─────────────────────────────────────────────
create table if not exists public.mail_log (
  user_id    uuid not null references auth.users(id) on delete cascade,
  kind       text not null check (kind ~ '^[a-z_]{1,32}$'),
  status     text not null default 'sending' check (status in ('sending', 'sent', 'failed')),
  created_at timestamptz not null default now(),
  sent_at    timestamptz,
  primary key (user_id, kind)
);

alter table public.mail_log enable row level security;
revoke all on public.mail_log from anon, authenticated;
grant select, insert, update, delete on public.mail_log to service_role;

commit;

-- ─────────────────────────────────────────────
-- 확인 (Run 뒤 결과 표에 아래 세 줄이 보이면 성공)
-- ─────────────────────────────────────────────
select 'artist_profiles' as 표, count(*) as 줄 from public.artist_profiles
union all
select 'exhibitions 판 번호 1인 전시', count(*) from public.exhibitions where rev = 1
union all
select 'mail_log', count(*) from public.mail_log;
