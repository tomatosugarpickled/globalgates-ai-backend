import time
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Redis
import json
import os
from dotenv import load_dotenv

load_dotenv()

embeddings = HuggingFaceEmbeddings(
    model_name="jhgan/ko-sbert-nli",
    model_kwargs={'device': 'cpu'},
    encode_kwargs={'normalize_embeddings': True}
)

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
INDEX_NAME = "semantic_cache_index"

index_schema = {
    "text": [{"name": "question"}],
    "tag": [{"name": "answer"}]
}


def _load_vector_store():
    return Redis.from_existing_index(
        embeddings,
        index_name=INDEX_NAME,
        redis_url=REDIS_URL,
        schema=index_schema
    )


def search_similar_question(question: str):
    score_threshold = 0.2

    try:
        vector_db = _load_vector_store()
        results = vector_db.similarity_search_with_score(question, k=1)
    except Exception as e:
        print(f"Redis 연결 실패 혹은 인덱스 없음: {e}")
        return None, None

    if not results:
        return None, None

    doc, score = results[0]
    if score > score_threshold:
        return None, score

    return doc.metadata.get("answer"), score


def save_question_answer(question: str, answer: str) -> None:
    Redis.from_texts(
        texts=[question],
        embedding=embeddings,
        metadatas=[{"question": question, "answer": answer}],
        index_name=INDEX_NAME,
        redis_url=REDIS_URL,
    )


async def ask_question_semantic_stream(llm, message):
    cached_answer, score = search_similar_question(message)
    results = []
    if cached_answer is not None:
        results = [(type("CachedDoc", (), {"metadata": {"answer": cached_answer}})(), score)]

    if results:
        doc, score = results[0]
        print(f"캐시 히트: {score:.4f}")

        cached_content = doc.metadata["answer"]
        for char in cached_content:
            time.sleep(0.005)
            content = char.replace("\n", "[BR]")
            payload = json.dumps({"text": content}, ensure_ascii=False)
            yield f"data: {payload}\n\n"
        return

    print(f"API 호출")
    full_content = ""
    for chunk in llm.stream(message):
        if chunk.content:
            full_content += chunk.content
            display_text = chunk.content.replace("\n", "[BR]")
            yield f"data: {json.dumps({'text': display_text}, ensure_ascii=False)}\n\n"

    if full_content:
        save_question_answer(message, full_content)
