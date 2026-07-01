from fastapi import APIRouter, status

from domain.chat import ChatQueryRequest, ChatQueryResponse
from service.chat_service import chat_service

router = APIRouter(prefix="/api/chat", tags=["Chat"])


@router.post("/query", response_model=ChatQueryResponse, status_code=status.HTTP_200_OK)
async def query(request: ChatQueryRequest):
    return await chat_service.ask(request.question)
