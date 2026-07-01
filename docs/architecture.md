# Architecture

GlobalGates의 메인 서비스는 Spring Boot가 담당하고, AI 기능은 FastAPI 서버로 분리했습니다.

이 구조를 선택한 이유는 AI 서버가 모델 파일, 임베딩 모델, RAG 문서 처리, OpenAI API 호출 등 일반 웹 서버와 다른 실행 비용과 의존성을 갖기 때문입니다. Spring 서버는 사용자 요청과 서비스 데이터를 관리하고, FastAPI 서버는 AI 계산을 담당하는 방식으로 역할을 나눴습니다.

```text
User
 |
 v
Spring Boot
 |
 | category / follow / rag request
 v
FastAPI
 |
 +-- PostgreSQL
 +-- S3
 +-- Redis
 +-- OpenAI
```

## Runtime Flow

1. Spring 서버가 사용자 요청을 받습니다.
2. AI 기능이 필요한 경우 FastAPI 서버로 요청합니다.
3. FastAPI 서버는 필요한 데이터를 PostgreSQL, S3, Redis에서 조회합니다.
4. 모델 또는 RAG 파이프라인을 실행합니다.
5. 결과를 Spring 서버로 반환합니다.

## Repository Boundary

- `router/`: HTTP 요청과 응답 모델을 연결합니다.
- `service/`: 실제 추천, 분류, RAG, 채팅 흐름을 처리합니다.
- `repository/`: DB 조회 SQL을 분리합니다.
- `core/`: 환경변수, 캐시, 임베딩, S3 같은 공통 기능을 둡니다.

