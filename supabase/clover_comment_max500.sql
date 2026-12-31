-- 클로버 한줄평: 최대 80자 → 500자 (2026-12-31)
-- 최소 5자 기준은 그대로다. 이미 남아 있는 2~4자 한줄평은 그대로 둔다(not valid).
-- 운영 DB 에 적용 완료. 여러 번 실행해도 안전하다.

alter table public.clover_comments drop constraint if exists clover_comments_body_min5;
alter table public.clover_comments drop constraint if exists clover_comments_body_len;
alter table public.clover_comments
  add constraint clover_comments_body_len
  check (char_length(btrim(body)) between 5 and 500) not valid;
