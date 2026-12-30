-- ════════════════════════════════════════════════
-- 🍀 클로버 지수: 교수님 이름으로 연구실 찾기
-- Supabase → SQL Editor 에 전체를 붙여넣고 Run. 여러 번 실행해도 안전합니다.
-- (clover_admin_labs_public.sql 다음에 실행)
--
--  · 목록(clover_board)에 지도교수 이름 칸(prof)을 하나 더해요. 나머지 칸과 공개 기준은 그대로예요.
--  · 운영자 등록 연구실(공개 정보)만 보내요. 연구실 정보 화면에는 이미 나오던 이름이에요.
--  · 회원이 만든 연구실의 교수님 성함은 지금처럼 보내지 않아요.
--  · 저장된 자료는 바뀌지 않아요.
-- ════════════════════════════════════════════════
begin;

drop function if exists public.clover_board();
create function public.clover_board()
returns table (id bigint, univ text, dept text, name text, topic text, created_at timestamptz,
               cnt int, pay numeric, guide numeric, mood numeric, balance numeric, total numeric,
               source text, homepage text, papers int, prof text)
language sql stable security definer set search_path = public as $$
  select l.id, l.univ, l.dept,
    case when l.source = 'admin' or count(v.user_id) >= 6 then l.name end,
    case when l.source = 'admin' or count(v.user_id) >= 6 then l.topic end,
    l.created_at,
    case when count(v.user_id) >= 6 then count(v.user_id)::int end,
    case when count(v.user_id) >= 6 then round(avg(v.pay),1) end,
    case when count(v.user_id) >= 6 then round(avg(v.guide),1) end,
    case when count(v.user_id) >= 6 then round(avg(v.mood),1) end,
    case when count(v.user_id) >= 6 then round(avg(v.balance),1) end,
    case when count(v.user_id) >= 6 then round(avg((v.pay+v.guide+v.mood+v.balance)/4.0),1) end,
    l.source,
    case when l.source = 'admin' then l.homepage end,
    case when l.source = 'admin' then (select count(*) from public.clover_lab_papers p where p.lab_id = l.id)::int else 0 end,
    case when l.source = 'admin' then l.prof end
  from public.clover_labs l
  left join public.clover_votes v on v.lab_id = l.id and v.status = 'approved'
  where not l.hidden
  group by l.id
  having l.source = 'admin' or count(v.user_id) > 0
  order by l.created_at desc
$$;
grant execute on function public.clover_board() to anon, authenticated;

commit;
