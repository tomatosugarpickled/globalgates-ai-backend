import asyncio
import unittest
from unittest.mock import AsyncMock, patch

from fastapi import HTTPException

from service.follow_service import FollowService


class FollowServiceTest(unittest.TestCase):
    def test_recommend_returns_ranked_rows(self):
        service = FollowService()
        me = {
            "member_id": 1,
            "member_bio": "수출 통관 물류",
            "category_text": "수출 물류",
            "category_count": 2,
        }
        candidates = [
            {
                "member_id": 2,
                "member_bio": "수출 물류 전문가",
                "category_text": "수출 물류",
                "follower_count": 10,
            },
            {
                "member_id": 3,
                "member_bio": "개발자 커뮤니티",
                "category_text": "개발",
                "follower_count": 5,
            },
        ]

        with patch(
            "service.follow_service.follow_repository.get_me",
            new=AsyncMock(return_value=me),
        ), patch(
            "service.follow_service.follow_repository.get_candidates",
            new=AsyncMock(return_value=candidates),
        ):
            result = asyncio.run(service.recommend(1, top_k=1))

        self.assertEqual(len(result["recommendations"]), 1)
        self.assertEqual(result["recommendations"][0]["memberId"], 2)
        self.assertEqual(result["recommendations"][0]["candidateSource"], "token_similarity")

    def test_recommend_filters_exclude_ids(self):
        service = FollowService()
        me = {
            "member_id": 1,
            "member_bio": "수출 통관 물류",
            "category_text": "수출 물류",
            "category_count": 2,
        }
        candidates = [
            {
                "member_id": 2,
                "member_bio": "수출 물류 전문가",
                "category_text": "수출 물류",
                "follower_count": 10,
            }
        ]

        with patch(
            "service.follow_service.follow_repository.get_me",
            new=AsyncMock(return_value=me),
        ), patch(
            "service.follow_service.follow_repository.get_candidates",
            new=AsyncMock(return_value=candidates),
        ):
            result = asyncio.run(service.recommend(1, exclude_ids=[2], top_k=5))

        self.assertEqual(result, {"recommendations": []})

    def test_recommend_raises_when_member_is_missing(self):
        service = FollowService()

        with patch(
            "service.follow_service.follow_repository.get_me",
            new=AsyncMock(return_value=None),
        ):
            with self.assertRaises(HTTPException):
                asyncio.run(service.recommend(1))
