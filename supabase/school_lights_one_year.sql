-- 🕯️ 불빛 지도: 고민이 보이는 기간을 30일 → 1년으로 (2026-12-30)
--  · 지도 불빛 수, 학교별 고민 목록, 시간 표시(지난달·N달 전) 함수 3개만 바꾼다. 저장된 글은 건드리지 않는다.
--  · school_lights.sql 을 이미 실행한 DB 에 한 번 실행. 여러 번 실행해도 괜찮다.
--  · 되돌리려면 아래 '1 year' 두 곳을 '30 days' 로 바꿔 다시 실행.

-- 뭉뚱그린 시간
create or replace function public.school_light_when(t timestamptz)
returns text language sql stable set search_path = public as $$
  select case
    when (t at time zone 'Asia/Seoul')::date = (now() at time zone 'Asia/Seoul')::date then '오늘'
    when (t at time zone 'Asia/Seoul')::date = (now() at time zone 'Asia/Seoul')::date - 1 then '어제'
    when t > now() - interval '7 days' then '이번 주'
    when t > now() - interval '14 days' then '지난주'
    when t > now() - interval '30 days' then '이번 달'
    when t > now() - interval '60 days' then '지난달'
    else floor(extract(epoch from now() - t) / 86400 / 30)::int || '달 전' end
$$;

-- 5) 지도: 학교별 최근 1년 불빛 수 (로그인 없이도 볼 수 있음)
create or replace function public.school_light_map()
returns table (univ text, cnt int, today int)
language sql stable security definer set search_path = public as $$
  select l.univ, count(*)::int,
         count(*) filter (where (l.created_at at time zone 'Asia/Seoul')::date = (now() at time zone 'Asia/Seoul')::date)::int
    from public.school_lights l
   where l.status = 'visible' and l.created_at > now() - interval '1 year'
   group by l.univ
$$;
grant execute on function public.school_light_map() to anon, authenticated;

-- 6) 한 학교의 고민 목록 (글쓴이 정보 없음)
create or replace function public.school_light_list(p_univ text, p_sort text default 'new', p_limit int default 30, p_before bigint default null)
returns table (id bigint, body text, at_label text, same_cnt int, cheer_cnt int, i_same boolean, i_cheer boolean, mine boolean)
language sql stable security definer set search_path = public as $$
  select l.id, l.body, public.school_light_when(l.created_at),
         (select count(*) from public.school_light_reacts r where r.light_id = l.id and r.kind = 'same')::int,
         (select count(*) from public.school_light_reacts r where r.light_id = l.id and r.kind = 'cheer')::int,
         exists(select 1 from public.school_light_reacts r where r.light_id = l.id and r.kind = 'same'  and r.user_id = auth.uid()),
         exists(select 1 from public.school_light_reacts r where r.light_id = l.id and r.kind = 'cheer' and r.user_id = auth.uid()),
         (auth.uid() is not null and l.user_id = auth.uid())
    from public.school_lights l
   where l.status = 'visible' and l.univ = p_univ
     and l.created_at > now() - interval '1 year'
     and (p_before is null or l.id < p_before)
   order by case when p_sort = 'hot' then (select count(*) from public.school_light_reacts r where r.light_id = l.id) end desc nulls last,
            l.id desc
   limit least(coalesce(p_limit, 30), 50)
$$;
grant execute on function public.school_light_list(text, text, int, bigint) to anon, authenticated;
