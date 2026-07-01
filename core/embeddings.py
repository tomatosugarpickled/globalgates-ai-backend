from langchain_huggingface import HuggingFaceEmbeddings

from core.config import settings

# 임베딩 모델은 메모리/디스크 비용이 커서 프로세스 전체에서 1개만 공유
_shared: HuggingFaceEmbeddings | None = None


# lazy singleton — 처음 호출될 때 모델 로드 (수백 MB)
def get_shared_embeddings() -> HuggingFaceEmbeddings:
    global _shared
    if _shared is None:
        _shared = HuggingFaceEmbeddings(
            model_name=settings.embedding_model_name,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    return _shared


# 부팅 시 1회 임베딩을 미리 돌려 첫 요청에서 지연이 튀는 걸 방지
def warmup() -> None:
    get_shared_embeddings().embed_query("warmup")
