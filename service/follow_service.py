import re
from collections import Counter
from math import sqrt

from fastapi import HTTPException

from repository.follow_repository import follow_repository


class FollowService:
    def __init__(self):
        return None

    def load(self):
        return None

    async def recommend(self, member_id: int, exclude_ids: list[int] | None = None, top_k: int = 5):
        if top_k <= 0:
            raise HTTPException(status_code=400, detail="topK는 1 이상이어야 합니다.")

        me = await follow_repository.get_me(member_id)
        if not me:
            raise HTTPException(status_code=404, detail="회원을 찾을 수 없습니다.")

        rows = await follow_repository.get_candidates(member_id)

        exclude_ids = {int(value) for value in (exclude_ids or [])}
        if exclude_ids:
            rows = [row for row in rows if int(row["member_id"]) not in exclude_ids]

        if not rows:
            return {"recommendations": []}

        me_text = self.build_text(me)

        if me_text:
            rows = self.rank_with_token_similarity(me_text, rows)
        else:
            rows.sort(key=lambda row: int(row.get("follower_count", 0)), reverse=True)
            for row in rows:
                row["score"] = float(row.get("follower_count", 0))
                row["candidate_source"] = "cold_start"

        recommendations = []
        for i, row in enumerate(rows[:top_k], start=1):
            recommendations.append(
                {
                    "memberId": int(row["member_id"]),
                    "categoryText": self.normalize_text(row.get("category_text")),
                    "score": round(float(row["score"]), 4),
                    "rankPosition": i,
                    "candidateSource": row["candidate_source"],
                }
            )

        return {"recommendations": recommendations}

    def build_text(self, row):
        bio = self.normalize_text(row.get("member_bio"))
        category_text = self.normalize_text(row.get("category_text"))
        return " ".join(value for value in [bio, category_text] if value).strip()

    def rank_with_token_similarity(self, me_text, rows):
        me_counter = Counter(me_text.split())
        if not me_counter:
            return []

        me_norm = self.get_norm(me_counter)

        result = []
        for row in rows:
            text = self.build_text(row)
            counter = Counter(text.split())
            score = self.get_similarity(me_counter, me_norm, counter)

            result.append(
                {
                    "member_id": int(row["member_id"]),
                    "category_text": self.normalize_text(row.get("category_text")),
                    "follower_count": int(row.get("follower_count", 0)),
                    "score": score,
                    "candidate_source": "token_similarity",
                }
            )

        result.sort(key=lambda row: row["score"], reverse=True)
        return result

    def normalize_text(self, value):
        value = (value or "").replace(",", " ").strip()
        value = re.sub(r"\s+", " ", value)
        return value

    def get_norm(self, counter):
        return sqrt(sum(value * value for value in counter.values()))

    def get_similarity(self, me_counter, me_norm, counter):
        if not counter:
            return 0.0

        norm = self.get_norm(counter)
        if norm == 0 or me_norm == 0:
            return 0.0

        common = set(me_counter) & set(counter)
        dot = sum(me_counter[word] * counter[word] for word in common)
        return dot / (me_norm * norm)


follow_service = FollowService()
