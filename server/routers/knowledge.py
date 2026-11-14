import logging
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from config import settings
from langchain_agent.rag import get_qdrant
from server.schemas import IngestResponse, KnowledgeStatusResponse

logger = logging.getLogger("server.knowledge")
router = APIRouter(prefix="/api/knowledge", tags=["Knowledge Base & Ingestion"])

is_ingesting = False


@router.get("/status", response_model=KnowledgeStatusResponse)
async def get_knowledge_status():
    """Check status of Qdrant collection and local PDF documents."""
    docs_dir = Path(settings.docs_dir)
    available_docs = [f.name for f in docs_dir.glob("*.pdf")] if docs_dir.exists() else []

    exists = False
    points_count = 0

    try:
        client = get_qdrant()
        info = client.get_collection(settings.collection_name)
        exists = True
        points_count = info.points_count
    except Exception:
        exists = False
        points_count = 0

    return KnowledgeStatusResponse(
        collection_name=settings.collection_name,
        storage_path=settings.qdrant_path,
        collection_exists=exists,
        points_count=points_count,
        available_documents=available_docs,
    )


def run_ingest():
    global is_ingesting
    try:
        from ingest import ingest_documents
        ingest_documents(docs_dir=settings.docs_dir)
    except Exception as exc:
        logger.error("Document ingestion failed: %s", exc)
    finally:
        is_ingesting = False


@router.post("/ingest", response_model=IngestResponse)
async def trigger_document_ingestion(background_tasks: BackgroundTasks):
    """Trigger background indexing of PDF documents in the docs directory."""
    global is_ingesting
    if is_ingesting:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An ingestion task is already running.",
        )

    docs_dir = Path(settings.docs_dir)
    pdf_files = list(docs_dir.glob("*.pdf")) if docs_dir.exists() else []
    if not pdf_files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No PDF files found in '{settings.docs_dir}' directory.",
        )

    is_ingesting = True
    background_tasks.add_task(run_ingest)

    return IngestResponse(
        status="started",
        message=f"Started ingestion for {len(pdf_files)} document(s) in background.",
        docs_found=len(pdf_files),
    )
