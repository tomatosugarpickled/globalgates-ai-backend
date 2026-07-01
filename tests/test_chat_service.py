import asyncio
import unittest

import service.chat_service as chat_service_module
from service.chat_service import ChatService


class ChatServiceResponseTest(unittest.IsolatedAsyncioTestCase):
    async def test_ask_returns_cached_response_when_semantic_cache_hits(self):
        original_rag_service = chat_service_module.rag_service
        original_search = chat_service_module.search_similar_question
        original_save = chat_service_module.save_question_answer

        class FakeRagService:
            async def ask(self, question: str) -> str:
                raise AssertionError("cache hit should not call rag service")

        chat_service_module.rag_service = FakeRagService()
        chat_service_module.search_similar_question = lambda question: ("캐시 응답", 0.12)
        chat_service_module.save_question_answer = lambda question, answer: None

        try:
            service = ChatService()
            response = await service.ask("질문")

            self.assertEqual(
                {
                    "answer": "캐시 응답",
                    "cached": True,
                    "sources": [],
                },
                response,
            )
        finally:
            chat_service_module.rag_service = original_rag_service
            chat_service_module.search_similar_question = original_search
            chat_service_module.save_question_answer = original_save

    async def test_ask_returns_structured_response_when_rag_answer_exists(self):
        original_rag_service = chat_service_module.rag_service
        original_search = chat_service_module.search_similar_question
        original_save = chat_service_module.save_question_answer
        saved = {}

        class FakeRagService:
            async def ask(self, question: str) -> str:
                return f"{question} 응답"

        chat_service_module.rag_service = FakeRagService()
        chat_service_module.search_similar_question = lambda question: (None, None)

        def fake_save(question: str, answer: str) -> None:
            saved["question"] = question
            saved["answer"] = answer

        chat_service_module.save_question_answer = fake_save

        try:
            service = ChatService()
            response = await service.ask("질문")

            self.assertEqual(
                {
                    "answer": "질문 응답",
                    "cached": False,
                    "sources": [],
                },
                response,
            )
            self.assertEqual({"question": "질문", "answer": "질문 응답"}, saved)
        finally:
            chat_service_module.rag_service = original_rag_service
            chat_service_module.search_similar_question = original_search
            chat_service_module.save_question_answer = original_save

    async def test_ask_returns_rag_response_even_when_cache_save_fails(self):
        original_rag_service = chat_service_module.rag_service
        original_search = chat_service_module.search_similar_question
        original_save = chat_service_module.save_question_answer

        class FakeRagService:
            async def ask(self, question: str) -> str:
                return "실제 응답"

        chat_service_module.rag_service = FakeRagService()
        chat_service_module.search_similar_question = lambda question: (None, None)

        def fake_save(question: str, answer: str) -> None:
            raise RuntimeError("cache save failed")

        chat_service_module.save_question_answer = fake_save

        try:
            service = ChatService()
            response = await service.ask("질문")

            self.assertEqual(
                {
                    "answer": "실제 응답",
                    "cached": False,
                    "sources": [],
                },
                response,
            )
        finally:
            chat_service_module.rag_service = original_rag_service
            chat_service_module.search_similar_question = original_search
            chat_service_module.save_question_answer = original_save

    async def test_ask_rejects_blank_question(self):
        service = ChatService()

        with self.assertRaises(Exception) as context:
            await service.ask("   ")

        self.assertIn("질문이 비어 있습니다.", str(context.exception))
