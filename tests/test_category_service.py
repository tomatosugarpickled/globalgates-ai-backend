import asyncio
import unittest


from domain.category import CategoryPredictResponse
from service.ai_service import AiService


class DummyModel:
    classes_ = [0, 1, 2]

    def predict_proba(self, inputs):
        return [[0.1, 0.7, 0.2]]


class DummyEncoder:
    def inverse_transform(self, values):
        mapping = {
            0: "물류",
            1: "수출",
            2: "통관",
        }
        return [mapping[value] for value in values]


class CategoryServiceTest(unittest.TestCase):
    def test_predict_category_returns_ranked_predictions(self):
        service = AiService(
            model=DummyModel(),
            encoder=DummyEncoder(),
        )

        result = asyncio.run(
            service.predict_category(
                "베트남 수출 절차 안내",
                "원산지 증명서와 통관 서류 준비 방법",
                "수출,통관,FTA",
            )
        )

        self.assertIsInstance(result, CategoryPredictResponse)
        self.assertEqual(result.predictions[0].categoryName, "수출")
        self.assertEqual(result.predictions[1].categoryName, "통관")
        self.assertEqual(result.predictions[2].categoryName, "물류")

    def test_predict_category_raises_when_text_is_empty(self):
        service = AiService(
            model=DummyModel(),
            encoder=DummyEncoder(),
        )

        with self.assertRaises(Exception):
            asyncio.run(service.predict_category("", "", ""))
