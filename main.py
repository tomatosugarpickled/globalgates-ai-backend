from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from database import db
from fastapi import FastAPI
from router import ai, chat, rag
from service.RAG_service import rag_service
from service.ai_service import ai_service


@asynccontextmanager
async def lifespan(app: FastAPI):
  # 1. 기존 DB 초기화
  await db.connect()

  # 2. 기존 AI 초기화
  ai_service.load_follow_artifacts()

  # 3. 새 RAG 초기화
  await rag_service.initialize()

  yield

  # 4. 종료 시 정리
  await db.disconnect()


app = FastAPI(lifespan=lifespan)
app.include_router(ai.router)
app.include_router(chat.router)
app.include_router(rag.router)



origins = [
    "http://localhost:10000", "https://globalgates-gg.store"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello {name}"}
