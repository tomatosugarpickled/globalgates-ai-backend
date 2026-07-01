# API Notes

## Category Predict

`POST /api/ai/category/predict`

```json
{
  "postTitle": "베트남 수출 절차 안내",
  "postContent": "원산지 증명서와 통관 서류 준비 방법을 정리합니다.",
  "postTag": "수출,통관,FTA"
}
```

응답은 상위 카테고리 후보와 점수를 반환합니다.

```json
{
  "predictions": [
    { "categoryName": "수출", "score": 0.71 },
    { "categoryName": "관세", "score": 0.18 },
    { "categoryName": "물류", "score": 0.07 }
  ]
}
```

## Follow Recommend

`POST /api/ai/follow/recommend`

```json
{
  "memberId": 1,
  "excludeIds": [3, 4],
  "topK": 5
}
```

추천 대상은 이미 팔로우한 회원과 차단 관계를 제외하고 계산합니다.

## RAG Ingest

`POST /api/rag/ingest`

```json
{
  "s3Key": "rag/2026/05/20/sample.pdf"
}
```

FastAPI 서버가 S3에서 문서를 다운로드한 뒤 RAG 인덱스에 적재합니다.

## RAG Query

`POST /api/rag/query`

```json
{
  "question": "이 문서에서 베트남 수출 시 주의해야 할 점을 알려줘."
}
```

## Chat Query

`POST /api/chat/query`

```json
{
  "question": "FTA 원산지 증명서는 언제 필요한가요?"
}
```

채팅 질의는 Redis 의미 캐시를 먼저 확인하고, 캐시가 없으면 RAG 질의를 수행합니다.

