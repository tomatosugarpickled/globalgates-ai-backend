from fastapi import APIRouter, status

from domain.RAG import (
    RagIngestRequest,
    RagIngestResponse,
    RagQueryRequest,
    RagQueryResponse,
)
from service.RAG_service import rag_service

router = APIRouter(prefix="/api/rag", tags=["RAG"])


@router.post("/ingest", response_model=RagIngestResponse, status_code=status.HTTP_200_OK)
async def ingest(request: RagIngestRequest):
    await rag_service.ingest_document_from_s3(request.s3Key)
    return RagIngestResponse(message="문서 적재가 완료되었습니다.")


@router.post("/query", response_model=RagQueryResponse, status_code=status.HTTP_200_OK)
async def query(request: RagQueryRequest):
    answer = await rag_service.ask(request.question)
    return RagQueryResponse(answer=answer)
