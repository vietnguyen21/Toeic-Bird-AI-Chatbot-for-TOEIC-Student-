import os
import uuid
import tempfile
import logging
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from typing import Dict, Any

from backend.app.core.auth import get_current_user
from backend.app.services.vision_service import vision_service
from backend.app.services.chat_service import chat_service

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_MIME_TYPES = ["image/jpeg", "image/png", "application/pdf"]

@router.post("/", tags=["Images"])
async def process_image(
    image_file: UploadFile = File(...),
    message: str = Form(""),
    mode: str = Form("auto"),
    session_id: str = Form(""),
    user: Dict[str, Any] = Depends(get_current_user),
):
    if image_file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported file type. Allowed types: {ALLOWED_MIME_TYPES}"
        )

    if image_file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File too large. Maximum size is 10MB."
        )

    ext = os.path.splitext(image_file.filename)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        content = await image_file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        ocr_result = vision_service.extract_text(tmp_path, image_file.content_type)
        extracted_text = ocr_result["text"]
        confidence = ocr_result["confidence"]

        if not extracted_text:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No text could be extracted from the image."
            )

        chat_res = await chat_service.get_chat_response(
            user_id=user["user_id"],
            message=message,
            mode=mode,
            image_text=extracted_text,
            session_id=session_id or None,
        )

        return {
            "request_id": str(uuid.uuid4()),
            "user_id": user["user_id"],
            "ocr_confidence": confidence,
            "needs_confirmation": ocr_result["needs_confirmation"],
            "extracted_text": extracted_text,
            "answer": chat_res["answer"],
            "structured": chat_res["structured"],
            "source": chat_res["source"],
        }

    except Exception as e:
        logger.error(f"Image processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
