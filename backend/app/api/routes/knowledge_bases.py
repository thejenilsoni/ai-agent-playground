"""Knowledge Base routes."""

import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.knowledge_base import KBDocuments, KnowledgeBase
from app.schemas.knowledge_base import (
    KBDocumentsResponse,
    KnowledgeBaseCreate,
    KnowledgeBaseResponse,
)

router = APIRouter(prefix="/api/knowledge-bases", tags=["knowledge-bases"])


@router.get("", response_model=list[KnowledgeBaseResponse])
async def list_knowledge_bases(db: AsyncSession = Depends(get_db)) -> list[KnowledgeBase]:
    """List all knowledge bases."""
    result = await db.execute(select(KnowledgeBase).order_by(KnowledgeBase.created_at.desc()))
    return list(result.scalars().all())


@router.post("", response_model=KnowledgeBaseResponse, status_code=201)
async def create_knowledge_base(
    kb_data: KnowledgeBaseCreate, db: AsyncSession = Depends(get_db)
) -> KnowledgeBase:
    """Create a new knowledge base."""
    kb = KnowledgeBase(
        name=kb_data.name,
        description=kb_data.description,
        embedding_model=kb_data.embedding_model,
        chunk_size=kb_data.chunk_size,
        chunk_overlap=kb_data.chunk_overlap,
    )
    db.add(kb)
    await db.flush()
    await db.refresh(kb)
    return kb


@router.get("/{kb_id}", response_model=KnowledgeBaseResponse)
async def get_knowledge_base(kb_id: str, db: AsyncSession = Depends(get_db)) -> KnowledgeBase:
    """Get a knowledge base by ID."""
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    return kb


@router.delete("/{kb_id}", status_code=204)
async def delete_knowledge_base(kb_id: str, db: AsyncSession = Depends(get_db)) -> None:
    """Delete a knowledge base."""
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")
    await db.delete(kb)


@router.post("/{kb_id}/documents", response_model=KBDocumentsResponse, status_code=201)
async def upload_document(
    kb_id: str, file: UploadFile, db: AsyncSession = Depends(get_db)
) -> KBDocuments:
    """Upload a document to a knowledge base."""
    # Verify KB exists
    result = await db.execute(select(KnowledgeBase).where(KnowledgeBase.id == kb_id))
    kb = result.scalar_one_or_none()
    if not kb:
        raise HTTPException(status_code=404, detail="Knowledge base not found")

    # Determine file type
    filename = file.filename or "unknown"
    file_ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "txt"
    if file_ext not in ("pdf", "txt", "md"):
        raise HTTPException(status_code=400, detail="Unsupported file type. Use PDF, TXT, or MD.")

    # Save file to disk
    upload_dir = os.path.join(settings.upload_dir, kb_id)
    os.makedirs(upload_dir, exist_ok=True)

    file_id = str(uuid.uuid4())
    file_path = os.path.join(upload_dir, f"{file_id}.{file_ext}")

    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    # Create document record
    doc = KBDocuments(
        kb_id=kb_id,
        filename=filename,
        file_path=file_path,
        file_type=file_ext,
        file_size=len(content),
        chunk_count=0,
        status="processing",
    )
    db.add(doc)
    await db.flush()
    await db.refresh(doc)

    # TODO: Trigger async processing to chunk and embed the document
    # For now, mark as ready
    doc.status = "ready"
    await db.flush()

    return doc


@router.delete("/{kb_id}/documents/{doc_id}", status_code=204)
async def delete_document(
    kb_id: str, doc_id: str, db: AsyncSession = Depends(get_db)
) -> None:
    """Delete a document from a knowledge base."""
    result = await db.execute(
        select(KBDocuments).where(KBDocuments.id == doc_id, KBDocuments.kb_id == kb_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Delete file from disk
    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)

    await db.delete(doc)
