import logging
import re
from pathlib import Path
from typing import List, Tuple

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from fastembed import TextEmbedding

from config import settings

from langchain_text_splitters import RecursiveCharacterTextSplitter 
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ingest")


def clean_ocr_text(text: str) -> str:
    """Normalize OCR artifacts, hyphens across line breaks, and whitespace."""
    text = text.replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "")
    text = re.sub(r"(\w+)-\n(\w+)", r"\1\2", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


def has_code_snippet(text: str) -> bool:
    """Detect whether chunk contains JSON-RPC, code, or technical protocol schemas."""
    indicators = (
        "jsonrpc", "tools/call", "resources/read", "prompts/get",
        "roots/list", "def ", "class ", "async def", "import ",
        "const ", "interface ", "type ", '"method":', '"params":',
        "stdio", "sse",
    )
    t = text.lower()
    return any(ind in t for ind in indicators)


def extract_pages(pdf_path: Path) -> List[Tuple[int, str]]:
    """Extract page number and raw text using PyMuPDF or pypdf."""
    from pypdf import PdfReader
    reader = PdfReader(str(pdf_path))
    return [(i, page.extract_text() or "") for i, page in enumerate(reader.pages, 1)]


def chunk_text(
    text: str,
    max_chars: int = settings.chunk_size,
    overlap: int = settings.chunk_overlap,
) -> List[str]:
    """Split text into chunks using RecursiveCharacterTextSplitter with overlap."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=max_chars,
        chunk_overlap=overlap,
        separators=["\n\n", "\n", " ", ""],
    )
    return [c.strip() for c in splitter.split_text(text) if len(c.strip()) > 30]


def ingest_documents(docs_dir: str = settings.docs_dir) -> None:
    """Extract text from PDFs in docs_dir, compute embeddings, and index into Qdrant."""
    docs_path = Path(docs_dir)
    pdf_files = sorted(docs_path.glob("*.pdf"))

    if not pdf_files:
        logger.warning("No PDF files found in '%s'.", docs_dir)
        return

    logger.info("Found %d PDF document(s) in %s", len(pdf_files), docs_path.resolve())

    all_chunks = []
    chunk_counter = 0

    for pdf_path in pdf_files:
        logger.info("Extracting text from %s...", pdf_path.name)
        try:
            pages = extract_pages(pdf_path)
            for page_num, raw_text in pages:
                cleaned = clean_ocr_text(raw_text)
                if len(cleaned) < 30:
                    continue

                for chunk_body in chunk_text(cleaned):
                    breadcrumb = f"{pdf_path.stem} > Page {page_num}"
                    formatted = f"[{breadcrumb}]\n\n{chunk_body}"

                    all_chunks.append({
                        "chunk_id": chunk_counter,
                        "source": pdf_path.name,
                        "page": page_num,
                        "headings": [f"Page {page_num}"],
                        "breadcrumb": breadcrumb,
                        "content": chunk_body,
                        "chunk_text": formatted,
                        "has_code": has_code_snippet(chunk_body),
                    })
                    chunk_counter += 1

        except Exception as exc:
            logger.error("Failed to parse %s: %s", pdf_path.name, exc)
            continue

    if not all_chunks:
        logger.warning("No valid text chunks generated.")
        return

    logger.info("Generated %d chunks. Computing embeddings with %s...", len(all_chunks), settings.embedding_model)
    embedder = TextEmbedding(model_name=settings.embedding_model)
    chunk_texts = [c["chunk_text"] for c in all_chunks]
    embeddings = list(embedder.embed(chunk_texts, batch_size=64))
    dim = len(embeddings[0])

    logger.info("Indexing vectors in Qdrant (%s)...", settings.qdrant_path)
    client = QdrantClient(path=settings.qdrant_path)

    # Recreate collection cleanly
    if client.collection_exists(settings.collection_name):
        client.delete_collection(settings.collection_name)

    client.create_collection(
        collection_name=settings.collection_name,
        vectors_config=VectorParams(size=dim, distance=Distance.COSINE),
    )

    points = [
        PointStruct(
            id=idx,
            vector=embedding.tolist(),
            payload={
                "chunk_id": chunk["chunk_id"],
                "source": chunk["source"],
                "page": chunk["page"],
                "headings": chunk["headings"],
                "breadcrumb": chunk["breadcrumb"],
                "content": chunk["content"],
                "chunk_text": chunk["chunk_text"],
                "has_code": chunk["has_code"],
            },
        )
        for idx, (chunk, embedding) in enumerate(zip(all_chunks, embeddings))
    ]

    # Batch upsert in chunks of 100
    batch_size = 100
    for i in range(0, len(points), batch_size):
        batch = points[i : i + batch_size]
        client.upsert(collection_name=settings.collection_name, points=batch, wait=True)

    info = client.get_collection(settings.collection_name)
    logger.info("Ingestion complete. Indexed %d points in '%s'.", info.points_count, settings.collection_name)
    client.close()


if __name__ == "__main__":
    ingest_documents()
