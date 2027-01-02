-- 클로버 한줄평 전문은 로그인한 사람에게만 (2027-01-01)
-- Supabase → SQL Editor 에 전체를 붙여넣고 Run. 여러 번 실행해도 안전하다.
--  · 로그인하지 않으면: 연구실마다 최근 2개, 앞 40자까지만
--  · 로그인하면: 지금처럼 최근 5개 전문
--  · total 은 그 연구실의 공개 한줄평 수 (화면에서 '전체 보기' 안내를 띄울지 정할 때만 쓴다)
-- 공개 기준(승인된 클로버 6명 이상)은 그대로다.
-- 되돌리려면 member_type_other.sql 의 5)번을 다시 실행한다.
begin;
drop function if exists public.clover_comments_public();
create function public.clover_comments_public()
returns table (id bigint, lab_id bigint, body text, created_at timestamptz, voter_group text, total int)
language sql stable security definer set search_path = public as $$
  select c.id, c.lab_id,
         case when auth.uid() is null and char_length(c.body) > 41 then rtrim(left(c.body, 40)) || '…' else c.body end,
         c.created_at, c.voter_group, c.total
  from (
    select c.*, public.clover_voter_group(p.member_type) voter_group,
           row_number() over (partition by c.lab_id order by c.created_at desc) rn,
           count(*) over (partition by c.lab_id)::int total
    from public.clover_comments c
    join public.clover_labs l on l.id = c.lab_id and not l.hidden
    left join public.profiles p on p.id = c.user_id
    where not c.hidden and c.status = 'approved'
      and (select count(*) from public.clover_votes v where v.lab_id = c.lab_id and v.status = 'approved') >= 6
  ) c where c.rn <= case when auth.uid() is null then 2 else 5 end
  order by c.lab_id, c.created_at desc
$$;
grant execute on function public.clover_comments_public() to anon, authenticated;
commit;
