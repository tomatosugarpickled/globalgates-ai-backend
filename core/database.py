import asyncpg
from contextlib import asynccontextmanager

from core.config import settings


# asyncpg 커넥션 풀을 감싸는 얇은 래퍼 — lifespan 에서 connect/disconnect 호출
class Database:
    def __init__(self):
        # 풀은 아직 없음 — connect() 시점에 생성
        self._pool: asyncpg.Pool | None = None

    # 풀 1회 생성 (idempotent)
    async def connect(self):
        if self._pool is None:
            self._pool = await asyncpg.create_pool(settings.database_url)

    # 풀 종료 — 앱 종료 시
    async def disconnect(self):
        if self._pool is not None:
            await self._pool.close()
            self._pool = None

    # repository 가 `async with db.get_connection() as conn` 패턴으로 1개 커넥션 빌려 씀
    @asynccontextmanager
    async def get_connection(self):
        async with self._pool.acquire() as connection:
            yield connection


# 모듈 전역 싱글톤
db = Database()
