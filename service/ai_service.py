from pathlib import Path

from fastapi import HTTPException

from domain.category import CategoryPredictionItem, CategoryPredictResponse
from service.follow_service import follow_service

BASE_DIR = Path(__file__).resolve().parents[1]
CATEGORY_MODEL_PATH = BASE_DIR / "globalgates_category_model.pkl"
CATEGORY_ENCODER_PATH = BASE_DIR / "globalgates_category_encoder.pkl"


class AiService:
    def __init__(self, model=None, encoder=None):
        self._model = model
        self._encoder = encoder

    def load_follow_artifacts(self):
        follow_service.load()

    async def predict_category(self, post_title: str, post_content: str, post_tag: str):
        post_title = (post_title or "").strip()
        post_content = (post_content or "").strip()
        post_tag = (post_tag or "").replace(",", " ").strip()

        text = " ".join(value for value in [post_title, post_content, post_tag] if value)
        if not text:
            raise HTTPException(status_code=400, detail="추천에 필요한 텍스트가 없습니다.")

        model = self._get_model()
        encoder = self._get_encoder()

        if hasattr(model, "predict_proba"):
            probabilities = model.predict_proba([text])[0]
            class_ids = list(model.classes_)
            ranked_indices = sorted(
                range(len(probabilities)),
                key=lambda i: probabilities[i],
                reverse=True,
            )[:3]

            predictions = []
            for i in ranked_indices:
                class_id = class_ids[i]
                category_name = encoder.inverse_transform([class_id])[0]
                predictions.append(
                    CategoryPredictionItem(
                        categoryName=category_name,
                        score=round(float(probabilities[i]), 4),
                    )
                )

            return CategoryPredictResponse(predictions=predictions)

        class_id = model.predict([text])[0]
        category_name = encoder.inverse_transform([class_id])[0]
        return CategoryPredictResponse(
            predictions=[
                CategoryPredictionItem(
                    categoryName=category_name,
                    score=1.0,
                )
            ]
        )

    async def recommend_follow_members(self, member_id: int, exclude_ids: list[int] | None = None, top_k: int = 5):
        return await follow_service.recommend(member_id, exclude_ids, top_k)

    def _get_model(self):
        if self._model is None:
            import joblib

            self._model = joblib.load(CATEGORY_MODEL_PATH)
        return self._model

    def _get_encoder(self):
        if self._encoder is None:
            import joblib

            self._encoder = joblib.load(CATEGORY_ENCODER_PATH)
        return self._encoder


ai_service = AiService()
