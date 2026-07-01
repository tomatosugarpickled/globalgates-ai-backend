from database import db


ME_SQL = """
with category_map as (
    select
        r.member_id,
        string_agg(distinct c.category_name, ' ') as category_text,
        count(distinct c.id)::int as category_count
    from tbl_member_category_rel r
    join tbl_category c on c.id = r.category_id
    group by r.member_id
)
select
    m.id as member_id,
    coalesce(m.member_bio, '') as member_bio,
    coalesce(cm.category_text, '') as category_text,
    coalesce(cm.category_count, 0) as category_count
from tbl_member m
left join category_map cm on cm.member_id = m.id
where m.id = $1
  and m.member_status = 'active'
"""


CANDIDATES_SQL = """
with category_map as (
    select
        r.member_id,
        string_agg(distinct c.category_name, ' ') as category_text,
        count(distinct c.id)::int as category_count
    from tbl_member_category_rel r
    join tbl_category c on c.id = r.category_id
    group by r.member_id
),
follower_map as (
    select
        f.following_id as member_id,
        count(*)::int as follower_count
    from tbl_follow f
    group by f.following_id
)
select
    m.id as member_id,
    coalesce(m.member_bio, '') as member_bio,
    coalesce(cm.category_text, '') as category_text,
    coalesce(cm.category_count, 0) as category_count,
    coalesce(fm.follower_count, 0) as follower_count
from tbl_member m
left join category_map cm on cm.member_id = m.id
left join follower_map fm on fm.member_id = m.id
where m.member_status = 'active'
  and m.id != $1
  and m.id not in (
      select f.following_id
      from tbl_follow f
      where f.follower_id = $1
  )
  and m.id not in (
      select b.blocked_id
      from tbl_block b
      where b.blocker_id = $1
  )
  and m.id not in (
      select b.blocker_id
      from tbl_block b
      where b.blocked_id = $1
  )
"""


class FollowRepository:
    async def get_me(self, member_id: int):
        async with db.get_connection() as conn:
            row = await conn.fetchrow(ME_SQL, member_id)

        return dict(row) if row else None

    async def get_candidates(self, member_id: int):
        async with db.get_connection() as conn:
            rows = await conn.fetch(CANDIDATES_SQL, member_id)

        return [dict(row) for row in rows]


follow_repository = FollowRepository()
