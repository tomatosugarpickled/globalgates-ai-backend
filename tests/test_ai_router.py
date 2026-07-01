import unittest
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from router.ai import router


class AiRouterTest(unittest.TestCase):
    def test_predict_category_endpoint_returns_predictions(self):
        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)

        mocked_response = {
            "predictions": [
                {"categoryName": "수출", "score": 0.7},
                {"categoryName": "통관", "score": 0.2},
                {"categoryName": "물류", "score": 0.1},
            ]
        }

        with patch(
            "router.ai.ai_service.predict_category",
            new=AsyncMock(return_value=mocked_response),
        ):
            response = client.post(
                "/api/ai/category/predict",
                json={
                    "postTitle": "베트남 수출 절차 안내",
                    "postContent": "원산지 증명서와 통관 서류 준비 방법",
                    "postTag": "수출,통관,FTA",
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["predictions"][0]["categoryName"], "수출")

    def test_recommend_follow_members_endpoint_returns_recommendations(self):
        app = FastAPI()
        app.include_router(router)
        client = TestClient(app)

        mocked_response = {
            "recommendations": [
                {
                    "memberId": 2,
                    "categoryText": "수출 물류",
                    "score": 0.91,
                    "rankPosition": 1,
                    "candidateSource": "token_similarity",
                }
            ]
        }

        with patch(
            "router.ai.ai_service.recommend_follow_members",
            new=AsyncMock(return_value=mocked_response),
        ):
            response = client.post(
                "/api/ai/follow/recommend",
                json={
                    "memberId": 1,
                    "excludeIds": [3, 4],
                    "topK": 5,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["recommendations"][0]["memberId"], 2)
