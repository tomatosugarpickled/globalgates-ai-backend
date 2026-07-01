from pathlib import Path
import json
import tempfile

import numpy as np
from fastapi import HTTPException

# 프로젝트 공용 설정/공용 임베딩 로더를 재사용한다.
# 이렇게 해야 모델명, API 키, 장치(cpu/gpu) 정책이 한 군데에서 관리된다.
from core.config import settings
from core.embeddings import get_shared_embeddings
from core.s3 import download_from_s3

# 실제 RAG 엔진 라이브러리
from lightrag.llm.openai import openai_complete_if_cache
from lightrag.utils import EmbeddingFunc
from raganything import RAGAnything, RAGAnythingConfig


RAG_SYSTEM_PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompt" / "prompt.yml"


def _extract_template_from_prompt_yml(raw: str) -> str:
    lines = raw.splitlines()
    for index, line in enumerate(lines):
        stripped = line.strip()
        if not stripped.startswith("template:"):
            continue

        key_indent = len(line) - len(line.lstrip())
        value = stripped.split(":", 1)[1].strip()
        if value not in {"|", ">"}:
            return value.strip('"').strip("'")

        block_lines = []
        for block_line in lines[index + 1 :]:
            block_stripped = block_line.strip()
            block_indent = len(block_line) - len(block_line.lstrip())
            if block_stripped and block_indent <= key_indent:
                break
            block_lines.append(block_line)

        non_blank_indents = [
            len(block_line) - len(block_line.lstrip())
            for block_line in block_lines
            if block_line.strip()
        ]
        trim_indent = min(non_blank_indents) if non_blank_indents else 0
        return "\n".join(block_line[trim_indent:] for block_line in block_lines).strip()

    raise RuntimeError("prompt.yml에 template 항목이 없습니다.")


def load_rag_system_prompt(prompt_path: Path = RAG_SYSTEM_PROMPT_PATH) -> str:
    raw = prompt_path.read_text(encoding="utf-8")

    try:
        import yaml

        prompt_data = yaml.safe_load(raw) or {}
        template = prompt_data.get("template")
    except Exception:
        template = _extract_template_from_prompt_yml(raw)

    if not isinstance(template, str) or not template.strip():
        raise RuntimeError("prompt.yml의 template 값이 비어 있습니다.")

    return template.strip()


class RagService:
    def __init__(self):
        # RAG 엔진 객체
        # initialize()가 끝나기 전까지는 None
        self._rag = None

        # 문서 적재 완료 여부
        # ingest_document()가 성공적으로 끝나야 True
        self._is_ready = False

    async def initialize(self):
        # 필수 설정이 없으면 앱 시작 자체를 실패시킨다.
        settings.require("openai_api_key")

        # 이미 초기화된 상태라면 중복 생성하지 않는다.
        # 앱 재시작 훅이나 테스트 중 중복 호출을 방어할 때 유용하다.
        if self._rag is not None:
            return

        self._rag = self._build_rag()
        self._is_ready = self._detect_ready_state()

    def _build_rag(self):
        config = RAGAnythingConfig(
            working_dir="./rag_storage",
            parser="docling",
            parse_method="auto",
            enable_image_processing=True,
            enable_table_processing=True,
            enable_equation_processing=True,
        )

        def llm_model_func(prompt, system_prompt=None, history_messages=None, **kwargs):
            return openai_complete_if_cache(
                settings.rag_openai_model_name,
                prompt,
                system_prompt=system_prompt,
                history_messages=history_messages or [],
                api_key=settings.openai_api_key,
                **kwargs,
            )

        shared_embeddings = get_shared_embeddings()

        async def embedding_wrapper(texts):
            vectors = shared_embeddings.embed_documents(texts)
            return np.array(vectors)

        embedding_func = EmbeddingFunc(
            embedding_dim=768,
            max_token_size=512,
            func=embedding_wrapper,
        )

        return RAGAnything(
            config=config,
            llm_model_func=llm_model_func,
            embedding_func=embedding_func,
        )

    def _detect_ready_state(self, status_path: Path | None = None) -> bool:
        target = status_path or Path("./rag_storage/kv_store_doc_status.json")
        if not target.exists():
            return False

        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return False

        for doc_status in raw.values():
            status = str(doc_status.get("status", "")).lower()
            if status == "processed":
                return True

        return False

    async def _ensure_query_engine_ready(self) -> None:
        if self._rag is None:
            raise RuntimeError("RAG service is not initialized.")

        init_result = await self._rag._ensure_lightrag_initialized()
        if not init_result or not init_result.get("success"):
            raise HTTPException(
                status_code=500,
                detail="RAG 질의 엔진 초기화에실패했습니다.",
            )

    async def ingest_document(self, file_path: str):
        # RAG 엔진 자체가 아직 준비 안 됐으면
        # 문서 적재 자체를 받으면 안 된다.
        if self._rag is None:
            raise RuntimeError("RAG service is not initialized.")

        # 사용자가 빈 문자열이나 공백만 넣는 경우 방어
        cleaned = (file_path or "").strip()
        if not cleaned:
            raise HTTPException(status_code=400, detail="문서 경로가 비어있습니다.")

        # resolve()로 절대경로화하면 현재 작업 디렉터리 기준 모호함을 줄일 수 있다.
        path = Path(cleaned).resolve()

        # 경로가 존재하지 않으면 404
        if not path.exists():
            raise HTTPException(status_code=404, detail="문서 파일을 찾을수없습니다.")

        # 존재는 하지만 디렉터리일 수도 있으므로 파일인지 확인
        if not path.is_file():
            raise HTTPException(status_code=400, detail="문서 경로가 파일이아닙니다.")

        # 여기서 실제 문서 분석/적재 수행
        await self._rag.process_document_complete(
            file_path=str(path),
            output_dir="./rag_output",
            parse_method="auto",
        )

        # 적재가 성공적으로 끝났으면 질의 가능 상태로 표시
        self._is_ready = True

    async def ingest_document_from_s3(self, s3_key: str):
        cleaned = (s3_key or "").strip()
        if not cleaned:
            raise HTTPException(status_code=400, detail="S3 key가 비어있습니다.")

        suffix = Path(cleaned).suffix or ".pdf"

        try:
            with tempfile.TemporaryDirectory(prefix="globalgates-rag-") as temp_dir:
                local_path = Path(temp_dir) / f"source{suffix}"
                download_from_s3(cleaned, local_path)
                await self.ingest_document(str(local_path))
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"S3 문서 적재에 실패했습니다: {e}",
            )

    async def ask(self, question: str) -> str:
        # 엔진 자체가 아직 준비 안 된 경우
        if self._rag is None:
            raise RuntimeError("RAG service is not initialized.")

        # 문서 적재 전에는 질의를 막는다.
        # 그래야 사용자가 왜 실패했는지 명확히 알 수 있다.
        if not self._is_ready:
            raise HTTPException(status_code=400, detail="RAG 문서가 아직적재되지않았습니다.")

        # 질문 입력값 검증
        cleaned = (question or "").strip()
        if not cleaned:
            raise HTTPException(status_code=400, detail="질문이 비어 있습니다.")

        await self._ensure_query_engine_ready()

        # 실제 질의
        result = await self._rag.aquery(
            cleaned,
            mode="hybrid",
            system_prompt=load_rag_system_prompt(),
        )

        # 라이브러리에서 None/빈값이 올 가능성까지 방어하고 싶다면
        # 아래처럼 한 번 더 확인할 수 있다.
        if not result:
            raise HTTPException(status_code=500, detail="RAG 응답 생성에실패했습니다.")

        return str(result)

    async def ask_stream(self, question: str):
        if self._rag is None:
            raise RuntimeError("RAG service is not initialized.")

        if not self._is_ready:
            raise HTTPException(status_code=400, detail="RAG 문서가 아직적재되지않았습니다.")

        cleaned = (question or "").strip()
        if not cleaned:
            raise HTTPException(status_code=400, detail="질문이 비어 있습니다.")

        await self._ensure_query_engine_ready()

        result = await self._rag.aquery(
            cleaned,
            mode="hybrid",
            stream=True,
            system_prompt=load_rag_system_prompt(),
        )

        # 라이브러리 설정이나 상위 호출 조건에 따라 문자열로 내려오는 경우도 한 번 막아둔다.
        if isinstance(result, str):
            if result:
                yield result
            return

        async for chunk in result:
            if chunk:
                yield str(chunk)


rag_service = RagService()
