from pydantic import BaseModel

class RagQueryRequest(BaseModel):
  question: str

class RagQueryResponse(BaseModel):
  answer: str

class RagIngestRequest(BaseModel):
  s3Key: str

class RagIngestResponse(BaseModel):
  message: str
