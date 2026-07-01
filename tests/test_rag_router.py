import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from router.rag import router


class RagRouterTest(unittest.TestCase):
    def test_ingest_endpoint_accepts_s3_key(self):
        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)

        with patch(
            "router.rag.rag_service.ingest_document_from_s3",
            new=AsyncMock(),
            create=True,
        ) as ingest_document_from_s3:
            response = client.post(
                "/api/rag/ingest",
                json={"s3Key": "rag/2026/05/20/sample.pdf"},
            )

        self.assertEqual(response.status_code, 200)
        ingest_document_from_s3.assert_awaited_once_with("rag/2026/05/20/sample.pdf")
