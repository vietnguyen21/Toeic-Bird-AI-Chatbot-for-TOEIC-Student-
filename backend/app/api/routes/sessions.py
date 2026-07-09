import uuid
import logging
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any

from backend.app.core.auth import get_current_user
from backend.app.db.supabase_client import supabase_db

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/", tags=["Sessions"])
async def create_session(
    user: Dict[str, Any] = Depends(get_current_user),
):
    session_id = str(uuid.uuid4())
    supabase_db.table("sessions").insert({
        "id": session_id,
        "user_id": user["user_id"],
    }).execute()
    return {
        "id": session_id,
        "user_id": user["user_id"],
        "title": "Trò chuyện mới",
    }


@router.get("/", tags=["Sessions"])
async def list_sessions(
    user: Dict[str, Any] = Depends(get_current_user),
):
    resp = supabase_db.table("sessions") \
        .select("id, title, summary, state, created_at, updated_at") \
        .eq("user_id", user["user_id"]) \
        .order("updated_at", desc=True) \
        .execute()
    return {"sessions": resp.data if hasattr(resp, "data") else resp}


@router.get("/{session_id}", tags=["Sessions"])
async def get_session(
    session_id: str,
    user: Dict[str, Any] = Depends(get_current_user),
):
    s_resp = supabase_db.table("sessions") \
        .select("*") \
        .eq("id", session_id) \
        .maybe_single() \
        .execute()
    session = s_resp.data if hasattr(s_resp, "data") else s_resp
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")

    msgs_resp = supabase_db.table("chat_history") \
        .select("*") \
        .eq("session_id", session_id) \
        .order("created_at") \
        .execute()
    messages = msgs_resp.data if hasattr(msgs_resp, "data") else msgs_resp

    return {**session, "messages": messages}


@router.patch("/{session_id}", tags=["Sessions"])
async def update_session_title(
    session_id: str,
    title: str,
    user: Dict[str, Any] = Depends(get_current_user),
):
    s_resp = supabase_db.table("sessions") \
        .select("user_id") \
        .eq("id", session_id) \
        .maybe_single() \
        .execute()
    session = s_resp.data if hasattr(s_resp, "data") else s_resp
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")

    supabase_db.table("sessions") \
        .update({"title": title, "updated_at": datetime.now(timezone.utc).isoformat()}) \
        .eq("id", session_id) \
        .execute()
    return {"success": True}


@router.delete("/{session_id}", tags=["Sessions"])
async def delete_session(
    session_id: str,
    user: Dict[str, Any] = Depends(get_current_user),
):
    s_resp = supabase_db.table("sessions") \
        .select("user_id") \
        .eq("id", session_id) \
        .maybe_single() \
        .execute()
    session = s_resp.data if hasattr(s_resp, "data") else s_resp
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session["user_id"] != user["user_id"]:
        raise HTTPException(status_code=403, detail="Not authorized")

    supabase_db.table("chat_history") \
        .delete() \
        .eq("session_id", session_id) \
        .execute()
    supabase_db.table("sessions") \
        .delete() \
        .eq("id", session_id) \
        .execute()
    return {"success": True}
