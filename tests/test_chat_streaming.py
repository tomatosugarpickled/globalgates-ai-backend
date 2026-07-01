import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import main
import router.chat as chat_router_module
from service.RAG_service import RagService
from fastapi.testclient import TestClient


class MainChatRouteTest(unittest.TestCase):
    def test_chat_query_route_is_registered(self):
        route_paths = {route.path for route in main.app.routes}
        self.assertIn("/api/chat/query", route_paths)

    def test_chat_query_route_returns_json_response(self):
        original_ask = chat_router_module.chat_service.ask
        chat_router_module.chat_service.ask = AsyncMock(
            return_value={
                "answer": "테스트 응답",
                "cached": False,
                "sources": [],
            }
        )

        try:
            with TestClient(main.app) as client:
                response = client.post("/api/chat/query", json={"question": "질문"})
        finally:
            chat_router_module.chat_service.ask = original_ask

        self.assertEqual(200, response.status_code)
        self.assertEqual(
            {
                "answer": "테스트 응답",
                "cached": False,
                "sources": [],
            },
            response.json(),
        )


class RagServiceStreamTest(unittest.IsolatedAsyncioTestCase):
    async def test_ask_passes_prompt_yml_template_as_system_prompt(self):
        service = RagService()

        class FakeRag:
            def __init__(self):
                self.system_prompt = None

            async def _ensure_lightrag_initialized(self):
                return {"success": True}

            async def aquery(self, question, mode="hybrid", stream=False, system_prompt=None):
                self.system_prompt = system_prompt
                return "응답"

        fake_rag = FakeRag()
        service._rag = fake_rag
        service._is_ready = True

        answer = await service.ask("질문")

        self.assertEqual("응답", answer)
        self.assertIsNotNone(fake_rag.system_prompt)
        self.assertIn("GlobalGates 서비스의 RAG 기반 문서 답변 assistant", fake_rag.system_prompt)
        self.assertIn("{context_data}", fake_rag.system_prompt)

    async def test_ask_stream_passes_prompt_yml_template_as_system_prompt(self):
        service = RagService()

        class FakeRag:
            def __init__(self):
                self.system_prompt = None

            async def _ensure_lightrag_initialized(self):
                return {"success": True}

            async def aquery(self, question, mode="hybrid", stream=False, system_prompt=None):
                self.system_prompt = system_prompt

                async def iterator():
                    yield "조각"

                return iterator()

        fake_rag = FakeRag()
        service._rag = fake_rag
        service._is_ready = True

        chunks = []
        async for chunk in service.ask_stream("질문"):
            chunks.append(chunk)

        self.assertEqual(["조각"], chunks)
        self.assertIsNotNone(fake_rag.system_prompt)
        self.assertIn("GlobalGates 서비스의 RAG 기반 문서 답변 assistant", fake_rag.system_prompt)
        self.assertIn("{context_data}", fake_rag.system_prompt)

    async def test_ask_stream_yields_chunks_from_rag_query(self):
        service = RagService()

        class FakeRag:
            def __init__(self):
                self.question = None
                self.mode = None
                self.stream = None
                self.initialized = False

            async def _ensure_lightrag_initialized(self):
                self.initialized = True
                return {"success": True}

            async def aquery(self, question, mode="hybrid", stream=False, system_prompt=None):
                self.question = question
                self.mode = mode
                self.stream = stream

                async def iterator():
                    yield "첫 번째 조각"
                    yield "두 번째 조각"

                return iterator()

        fake_rag = FakeRag()
        service._rag = fake_rag
        service._is_ready = True

        chunks = []
        async for chunk in service.ask_stream("질문입니다"):
            chunks.append(chunk)

        self.assertEqual(["첫 번째 조각", "두 번째 조각"], chunks)
        self.assertEqual("질문입니다", fake_rag.question)
        self.assertEqual("hybrid", fake_rag.mode)
        self.assertTrue(fake_rag.stream)
        self.assertTrue(fake_rag.initialized)

    async def test_ask_initializes_lightrag_before_query(self):
        service = RagService()

        class FakeRag:
            def __init__(self):
                self.initialized = False

            async def _ensure_lightrag_initialized(self):
                self.initialized = True
                return {"success": True}

            async def aquery(self, question, mode="hybrid", stream=False, system_prompt=None):
                return "응답"

        fake_rag = FakeRag()
        service._rag = fake_rag
        service._is_ready = True

        answer = await service.ask("질문")

        self.assertEqual("응답", answer)
        self.assertTrue(fake_rag.initialized)


class RagServiceReadyStateTest(unittest.TestCase):
    def test_detect_ready_state_returns_true_when_processed_document_exists(self):
        service = RagService()

        with TemporaryDirectory() as temp_dir:
            status_path = Path(temp_dir) / "kv_store_doc_status.json"
            status_path.write_text(
                json.dumps(
                    {
                        "doc-1": {"status": "processed"},
                        "doc-2": {"status": "handling"},
                    }
                ),
                encoding="utf-8",
            )

            self.assertTrue(service._detect_ready_state(status_path))

    def test_detect_ready_state_returns_false_when_only_handling_documents_exist(self):
        service = RagService()

        with TemporaryDirectory() as temp_dir:
            status_path = Path(temp_dir) / "kv_store_doc_status.json"
            status_path.write_text(
                json.dumps(
                    {
                        "doc-1": {"status": "handling"},
                        "doc-2": {"status": "failed"},
                    }
                ),
                encoding="utf-8",
            )

            self.assertFalse(service._detect_ready_state(status_path))
