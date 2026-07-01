# GlobalGates AI Backend

GlobalGates 프로젝트에서 게시글 카테고리 추천, 회원 추천, 무역 문서 질의응답 기능을 분리해 구현한 FastAPI 기반 AI 서버입니다.

처음에는 노트북에서 분류 모델, 추천 로직, RAG 흐름을 실험했고, 이후 Spring 서버와 연동할 수 있도록 API 형태로 정리했습니다. 공개 저장소에는 API 키, DB 접속 정보, 원천 데이터, 학습된 모델 파일은 포함하지 않았습니다.

## GlobalGates AI 포트폴리오 흐름

이 저장소는 GlobalGates AI 포트폴리오 중 **API 구현 단계**에 해당합니다.

1. `study-llm`: LLM, LangChain, RAG를 학습하며 정리한 실습 저장소
2. `globalgates-ai-project`: GlobalGates 서비스에 적용할 AI 기능을 노트북으로 실험한 저장소
3. `globalgates-ai-backend`: 실험한 기능을 FastAPI 기반 API 서버로 구현한 저장소

## 담당 기능

- 게시글 제목, 본문, 태그 기반 카테고리 추천 API
- 회원 bio와 관심 카테고리 기반 팔로우 추천 API
- S3에 업로드된 PDF 문서 적재 API
- 무역 문서 기반 RAG 질의응답 API
- Redis 의미 캐시를 활용한 반복 질문 응답 최적화

## 시스템 구조

```text
Spring Boot main server
        |
        | HTTP
        v
FastAPI AI server
        |
        +-- PostgreSQL: 회원, 카테고리, 팔로우 데이터 조회
        +-- S3: RAG 대상 PDF 다운로드
        +-- Redis: 의미 캐시 및 벡터 검색
        +-- OpenAI API: RAG 답변 생성
```

AI 기능을 Spring 서버 안에 직접 넣지 않고 FastAPI 서버로 분리했습니다. 모델 로딩, RAG 문서 처리, 임베딩 같은 작업은 실행 비용과 의존성이 크기 때문에 별도 서버로 분리하는 편이 관리하기 쉽다고 판단했습니다.

## 주요 API

| Method | Endpoint | 설명 |
| --- | --- | --- |
| POST | `/api/ai/category/predict` | 게시글 텍스트 기반 카테고리 Top-3 추천 |
| POST | `/api/ai/follow/recommend` | 회원 관심사 기반 팔로우 추천 |
| POST | `/api/rag/ingest` | S3 PDF 문서를 RAG 인덱스로 적재 |
| POST | `/api/rag/query` | 적재된 문서 기반 질의응답 |
| POST | `/api/chat/query` | RAG 응답과 의미 캐시를 함께 사용하는 채팅 질의 |

자세한 요청/응답 예시는 [docs/api.md](docs/api.md)에 정리했습니다.

## 구현하면서 고려한 점

- 카테고리 추천은 모델이 `predict_proba`를 지원하면 상위 3개 후보와 점수를 함께 반환하도록 만들었습니다.
- 팔로우 추천은 이미 팔로우한 회원과 차단 관계를 제외한 뒤, bio와 관심 카테고리 텍스트 유사도로 후보를 정렬했습니다.
- RAG 문서 적재는 S3 key를 받아 임시 파일로 다운로드한 뒤 처리합니다. 서버 로컬 경로를 외부에 직접 노출하지 않기 위해서입니다.
- 반복 질문은 Redis 의미 캐시를 먼저 확인하고, 캐시가 없을 때만 RAG 질의를 수행하도록 구성했습니다.
- 공개 저장소에서는 모델 파일과 RAG 저장소를 제외했습니다. 실행하려면 별도 모델 artifact와 환경변수가 필요합니다.

## 실행 방법

```powershell
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

`.env` 값을 채운 뒤 실행합니다.

```powershell
uvicorn main:app --host 127.0.0.1 --port 8000
```

## 테스트

```powershell
python -m unittest discover -s tests -v
```

현재 테스트는 라우터, 카테고리 서비스, 팔로우 추천, DB 설정, 채팅 캐시 흐름을 중심으로 작성했습니다. RAG와 임베딩 관련 테스트는 의존성이 크기 때문에 실행 환경에 따라 추가 패키지 설치가 필요할 수 있습니다.

## 프로젝트 구조

```text
core/          환경 설정, Redis 캐시, S3, 임베딩 공통 모듈
domain/        FastAPI 요청/응답 모델
repository/    PostgreSQL 조회 쿼리
router/        API endpoint
service/       카테고리 추천, 팔로우 추천, RAG, 채팅 서비스
prompt/        RAG 응답 프롬프트
tests/         unittest 기반 테스트
docs/          포트폴리오 문서
samples/       API 요청 예시
```

## 한계와 개선 방향

- 학습된 카테고리 모델 파일은 저장소에 포함하지 않았습니다. 실제 실행 환경에서는 모델 artifact 관리 방식이 필요합니다.
- 추천 로직은 현재 텍스트 토큰 유사도 중심입니다. 이후에는 팔로우 그래프, 활동 이력, 국가/산업 정보를 함께 반영할 수 있습니다.
- RAG 응답에는 현재 출처 목록을 구조화해서 반환하지 않습니다. 실서비스에서는 문서명, 페이지, 근거 문단을 함께 내려주는 방식이 필요합니다.
- API 내부 인증 토큰 설정은 준비되어 있지만, 공개 코드에서는 실제 운영 보안 설정을 제외했습니다.

## 관련 저장소

- `study-llm`: LLM, LangChain, RAG 학습 정리
- `globalgates-ai-project`: GlobalGates AI 기능 실험 및 모델링

