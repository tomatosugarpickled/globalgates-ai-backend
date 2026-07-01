from typing import List

from pydantic import BaseModel

# 공통 필드
# Base 모델은 초기화 생성자가 만들어져 있다.
class CategoryPredictRequest(BaseModel):
    postTitle: str
    postContent: str
    postTag: str


class CategoryPredictionItem(BaseModel):
    categoryName: str
    score: float


class CategoryPredictResponse(BaseModel):
    predictions: List[CategoryPredictionItem]
