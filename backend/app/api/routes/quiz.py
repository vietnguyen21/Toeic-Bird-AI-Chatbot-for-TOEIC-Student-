import os
import tempfile
import json
import re
import logging
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from typing import Dict, Any

from backend.app.core.auth import get_current_user
from backend.app.services.vision_service import vision_service
from backend.app.services.gemini_service import gemini_service
from backend.app.services.llm_service import llm_service
from backend.app.db.supabase_client import supabase_db
from backend.app.llm.quiz_prompt import QUIZ_SYSTEM_PROMPT

logger = logging.getLogger(__name__)

router = APIRouter()

MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_MIME_TYPES = ["image/jpeg", "image/png", "application/pdf"]


def _extract_json(text: str):
    cleaned = text.strip()
    match = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    brace_start = cleaned.find("{")
    brace_end = cleaned.rfind("}")
    if brace_start != -1 and brace_end > brace_start:
        try:
            return json.loads(cleaned[brace_start:brace_end + 1])
        except json.JSONDecodeError:
            pass
    return None

@router.post("/generate", tags=["Quiz"])
async def generate_quiz(
    image_file: UploadFile = File(...),
    part_type: str = Form("both"),
    num_questions: int = Form(10),
    user: Dict[str, Any] = Depends(get_current_user),
):
    user_id = user["user_id"]
    if part_type not in ("5", "6", "both"):
        raise HTTPException(status_code=400, detail="part_type must be '5', '6', or 'both'")
    if num_questions < 1 or num_questions > 30:
        raise HTTPException(status_code=400, detail="num_questions must be between 1 and 30")
    if image_file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type. Allowed: {ALLOWED_MIME_TYPES}")
    if image_file.size > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large. Maximum size is 10MB.")

    ext = os.path.splitext(image_file.filename)[1] or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        content = await image_file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        ocr_result = vision_service.extract_text(tmp_path, image_file.content_type)
        extracted_text = ocr_result.get("text", "").strip()

        content_source = extracted_text
        if not content_source:
            logger.info("OCR empty, trying Gemini vision caption")
            with open(tmp_path, "rb") as f:
                image_data = f.read()
            caption = await gemini_service.generate_caption(image_data, image_file.content_type)
            if caption:
                content_source = caption
            else:
                raise HTTPException(
                    status_code=422,
                    detail="Could not extract any content from the image. Please upload a clearer image of TOEIC study material."
                )

        prompt = (
            f"Create a TOEIC quiz based on this content:\n\n--- CONTENT ---\n"
            f"{content_source}\n--- END CONTENT ---\n\n"
            f"Part type: {part_type}\nNumber of questions: {num_questions}\n\n"
            f"Generate exactly {num_questions} TOEIC questions. Respond with valid JSON only."
        )

        messages = [
            {"role": "system", "content": QUIZ_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]

        llm_output, source = await llm_service.generate_answer(messages, mode="auto", force_json=True)

        if isinstance(llm_output, dict):
            parsed = llm_output
        else:
            parsed = _extract_json(llm_output)

        if parsed is None:
            logger.error(f"LLM returned unparseable: {llm_output[:500]}")
            raise HTTPException(status_code=500, detail="Quiz generation failed: AI returned invalid format.")

        title = parsed.get("title", "TOEIC Quiz")
        questions_data = parsed.get("questions", [])

        if not questions_data:
            raise HTTPException(status_code=500, detail="LLM returned no questions")

        quiz_insert = {
            "user_id": user_id,
            "title": title[:200],
            "part_type": part_type,
            "num_questions": len(questions_data),
        }

        db_resp = supabase_db.table("quizzes").insert(quiz_insert).execute()
        if not db_resp.data:
            raise HTTPException(status_code=500, detail="Failed to save quiz")
        quiz_data = db_resp.data[0] if isinstance(db_resp.data, list) else db_resp.data
        quiz_id = quiz_data["id"]

        question_rows = []
        for q in questions_data:
            question_rows.append({
                "quiz_id": quiz_id,
                "question_number": q.get("question_number", 1),
                "question_text": q.get("question_text", ""),
                "options": q.get("options", {}),
                "correct_answer": q.get("correct_answer", "A"),
                "part_type": q.get("part_type", "5"),
            })

        supabase_db.table("quiz_questions").insert(question_rows).execute()

        return {
            "quiz_id": quiz_id,
            "title": title,
            "part_type": part_type,
            "num_questions": len(questions_data),
            "questions": questions_data,
            "source": source,
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Quiz generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@router.get("/", tags=["Quiz"])
async def list_quizzes(user: Dict[str, Any] = Depends(get_current_user)):
    user_id = user["user_id"]
    resp = supabase_db.table("quizzes") \
        .select("id, title, part_type, num_questions, created_at") \
        .eq("user_id", user_id) \
        .order("created_at", desc=True) \
        .execute()
    return {"quizzes": resp.data}


@router.get("/{quiz_id}", tags=["Quiz"])
async def get_quiz(quiz_id: str):
    quiz_resp = supabase_db.table("quizzes") \
        .select("*") \
        .eq("id", quiz_id) \
        .maybe_single() \
        .execute()
    quiz_data = quiz_resp.data if hasattr(quiz_resp, "data") else quiz_resp
    if not quiz_data:
        raise HTTPException(status_code=404, detail="Quiz not found")

    questions_resp = supabase_db.table("quiz_questions") \
        .select("*") \
        .eq("quiz_id", quiz_id) \
        .order("question_number") \
        .execute()

    return {
        **quiz_resp.data,
        "questions": questions_resp.data,
    }


@router.delete("/{quiz_id}", tags=["Quiz"])
async def delete_quiz(quiz_id: str, user: Dict[str, Any] = Depends(get_current_user)):
    quiz_resp = supabase_db.table("quizzes") \
        .select("id, user_id") \
        .eq("id", quiz_id) \
        .maybe_single() \
        .execute()
    quiz_data = quiz_resp.data if hasattr(quiz_resp, "data") else quiz_resp
    if not quiz_data:
        raise HTTPException(status_code=404, detail="Quiz not found")
    if quiz_data["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this quiz")

    supabase_db.table("quiz_questions") \
        .delete() \
        .eq("quiz_id", quiz_id) \
        .execute()
    supabase_db.table("quizzes") \
        .delete() \
        .eq("id", quiz_id) \
        .execute()
    return {"success": True}
