from fastapi import APIRouter, status
from domain.category import CategoryPredictRequest, CategoryPredictResponse
from domain.follow import FollowRecommendationResponse, FollowRecommendationRequest
from service.ai_service import ai_service

router = APIRouter(prefix="/api/ai", tags=["AI"])


@router.post("/category/predict", response_model=CategoryPredictResponse, status_code=status.HTTP_200_OK)
async def predict_category(request: CategoryPredictRequest):
    return await ai_service.predict_category(
        request.postTitle,
        request.postContent,
        request.postTag,
    )


@router.post("/follow/recommend", response_model=FollowRecommendationResponse, status_code=status.HTTP_200_OK)
async def recommend_follow_members(request: FollowRecommendationRequest):
  return await ai_service.recommend_follow_members(
      request.memberId,
      request.excludeIds,
      request.topK,
  )
