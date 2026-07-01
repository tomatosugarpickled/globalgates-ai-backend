from typing import List

from pydantic import BaseModel


class FollowRecommendationRequest(BaseModel):
    memberId: int
    excludeIds: List[int]
    topK: int


class FollowRecommendationItem(BaseModel):
    memberId: int
    categoryText: str
    score: float
    rankPosition: int
    candidateSource: str


class FollowRecommendationResponse(BaseModel):
    recommendations: List[FollowRecommendationItem]
