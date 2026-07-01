import asyncio
import logging
import queue
import threading

from fastapi import HTTPException

from core.cache import ask_question_semantic_stream
from core.cache import save_question_answer, search_similar_question
from service.RAG_service import rag_service

logger = logging.getLogger(__name__)


class _Chunk:
    def __init__(self, content: str):
        self.content = content


class _RagStreamAdapter:
    def __init__(self, rag):
        self._rag = rag

    def stream(self, message: str):
        chunk_queue: queue.Queue[tuple[str, object]] = queue.Queue()

        async def produce():
            try:
                async for chunk in self._rag.ask_stream(message):
                    chunk_queue.put(("chunk", chunk))
            except Exception as exc:
                chunk_queue.put(("error", exc))
            finally:
                chunk_queue.put(("done", None))

        # 기존 cache 코드는 동기 stream()을 기대하므로 여기서만 비동기 스트림을 다리 놓는다.
        def runner():
            asyncio.run(produce())

        thread = threading.Thread(target=runner, daemon=True)
        thread.start()

        while True:
            kind, payload = chunk_queue.get()

            if kind == "chunk":
                if payload:
                    yield _Chunk(str(payload))
                continue

            if kind == "error":
                raise payload

            break


class ChatService:
    def __init__(self):
        self._adapter = _RagStreamAdapter(rag_service)

    async def ask(self, question: str) -> dict:
        cleaned = (question or "").strip()
        if not cleaned:
            raise HTTPException(status_code=400, detail="질문이 비어 있습니다.")

        cached_answer, _score = search_similar_question(cleaned)
        if cached_answer is not None:
            return {
                "answer": cached_answer,
                "cached": True,
                "sources": [],
            }

        answer = await rag_service.ask(cleaned)
        try:
            # 캐시 저장이 실패해도 사용자 응답 자체는 깨지지 않게 둔다.
            save_question_answer(cleaned, answer)
        except Exception as exc:
            logger.warning("semantic cache save failed: %s", exc)

        return {
            "answer": answer,
            "cached": False,
            "sources": [],
        }

    async def ask_stream(self, question: str):
        cleaned = (question or "").strip()
        if not cleaned:
            raise HTTPException(status_code=400, detail="질문이 비어 있습니다.")

        loop = asyncio.get_running_loop()
        event_queue: asyncio.Queue[tuple[str, object]] = asyncio.Queue()

        def push(kind: str, payload: object):
            if loop.is_closed():
                return

            coro = event_queue.put((kind, payload))
            try:
                future = asyncio.run_coroutine_threadsafe(
                    coro,
                    loop,
                )
                future.result()
            except RuntimeError:
                coro.close()
                return

        async def produce():
            emitted_any = False
            try:
                async for event in ask_question_semantic_stream(self._adapter, cleaned):
                    emitted_any = True
                    push("event", event)
            except Exception as exc:
                if emitted_any:
                    logger.warning("chat stream finished with a late cache error: %s", exc)
                else:
                    push("error", exc)
            finally:
                push("done", None)

        # cache 구현 안에는 time.sleep 같은 블로킹 구간이 있어서 메인 루프 바깥으로 분리한다.
        def runner():
            asyncio.run(produce())

        thread = threading.Thread(target=runner, daemon=True)
        thread.start()

        while True:
            kind, payload = await event_queue.get()

            if kind == "event":
                yield str(payload)
                continue

            if kind == "error":
                raise payload

            break


chat_service = ChatService()
