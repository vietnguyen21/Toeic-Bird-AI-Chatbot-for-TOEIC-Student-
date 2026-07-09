from fastapi import APIRouter, UploadFile, File, Form
from typing import Optional

router = APIRouter()

@router.post("/upload", tags=["Documents"])
async def upload_document(
    user_id: str = Form(...),
    title: str = Form(...),
    file: UploadFile = File(...)
):
    """
    Upload PDF textbook to the system.
    """
    return {
        "document_id": "doc-uuid-456",
        "status": "processing",
        "message": "Document is being processed"
    }

@router.get("/{document_id}/status", tags=["Documents"])
async def get_doc_status(document_id: str):
    """
    Check the processing status of a document.
    """
    return {
        "document_id": document_id,
        "status": "ready",
        "chunks_count": 128
    }
