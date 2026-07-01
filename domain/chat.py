from pydantic import BaseModel


class ChatQueryRequest(BaseModel):
    question: str


class ChatQueryResponse(BaseModel):
    answer: str
    cached: bool
    sources: list[dict]
