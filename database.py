from contextlib import asynccontextmanager
import os
from urllib.parse import quote_plus
from dotenv import load_dotenv

try:
    import asyncpg
except ModuleNotFoundError:
    asyncpg = None

# .env 파일을 읽어서 환경 변수로 등록
load_dotenv()


def build_database_url():
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        return database_url

    db_user = os.getenv("DB_USER")
    db_password = os.getenv("DB_PASSWORD")
    db_host = os.getenv("DB_HOST")
    db_port = os.getenv("DB_PORT")
    db_name = os.getenv("DB_NAME")

    if not all([db_user, db_password, db_host, db_port, db_name]):
        return None

    return (
        f"postgresql://{quote_plus(db_user)}:{quote_plus(db_password)}"
        f"@{db_host}:{db_port}/{db_name}"
    )

class Database:
    def __init__(self):
        self._pool = None
        self.url = build_database_url()

    async def connect(self):
        if asyncpg is None or not self.url:
            return
        if not self._pool:
            # .env에서 가져온 URL 사용
            self._pool = await asyncpg.create_pool(self.url)

    async def disconnect(self):
        if self._pool:
            await self._pool.close()

    @asynccontextmanager
    async def get_connection(self):
        # pool.acquire()는 비동기 컨텍스트 매니저를 반환함
        if self._pool is None:
            raise RuntimeError("데이터베이스 풀이 초기화되지 않았습니다.")
        async with self._pool.acquire() as connection:
            yield connection

db = Database()
