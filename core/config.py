import os
from dotenv import load_dotenv

load_dotenv()


# 앱 전역 설정 — .env 의 환경변수를 한 곳에 모아 타입 변환까지 마친다
class Settings:
    def __init__(self):
        # Postgres 접속 URL (asyncpg)
        self.database_url = os.getenv("DATABASE_URL")
        # 의미적 캐시용 Redis (Stack — RediSearch 모듈 필요)
        self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6380")
        # OpenAI API 키 — RAG 답변 생성에 사용
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        # Spring 내부 호출 검증용 사전 공유 토큰
        self.internal_ai_token = os.getenv("INTERNAL_AI_TOKEN")
        # 토큰 1글자당 지연 — 타이핑 효과 (KakaoTalk/iMessage 느낌)
        self.stream_char_delay_sec = float(os.getenv("STREAM_CHAR_DELAY_SEC", "0.03"))
        # 캐시 유사도 임계값 — 작을수록 엄격 (정확히 같아야 hit)
        self.cache_score_threshold = float(os.getenv("CACHE_SCORE_THRESHOLD", "0.3"))
        # Redis 인덱스 이름
        self.cache_index_name = os.getenv("CACHE_INDEX_NAME", "video_chat_rag_cache")
        # 한국어 임베딩 모델 (HuggingFace)
        self.embedding_model_name = os.getenv("EMBEDDING_MODEL_NAME", "jhgan/ko-sbert-nli")
        # 일반 용도 텍스트 모델 (저렴한 tier)
        self.openai_model_name = os.getenv("OPENAI_MODEL_NAME", "gpt-4.1-nano")
        # RAG 답변 생성 전용 모델 (상위 tier)
        self.rag_openai_model_name = os.getenv("RAG_OPENAI_MODEL_NAME", "gpt-4.1-mini")

    # 필수 키가 비어있으면 즉시 에러 — 부팅 시점에 호출
    def require(self, *keys: str) -> None:
        missing = [k for k in keys if not getattr(self, k, None)]
        if missing:
            raise RuntimeError(f"Missing required env keys: {missing}")


# 모듈 전역 싱글톤 — `from core.config import settings` 로 사용
settings = Settings()
