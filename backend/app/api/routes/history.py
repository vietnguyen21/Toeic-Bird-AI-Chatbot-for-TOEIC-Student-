from fastapi import APIRouter, Depends
from typing import Dict, Any

from backend.app.core.auth import get_current_user
from backend.app.db.supabase_client import supabase_db

router = APIRouter()


@router.get("/", tags=["History"])
async def get_history(
    limit: int = 20,
    session_id: str = "",
    user: Dict[str, Any] = Depends(get_current_user),
):
    user_id = user["user_id"]
    if session_id:
        resp = supabase_db.table("chat_history") \
            .select("*") \
            .eq("session_id", session_id) \
            .order("created_at", desc=True).limit(limit).execute()
    else:
        s_resp = supabase_db.table("sessions").select("id").eq("user_id", user_id).execute()
        ids = [s["id"] for s in (s_resp.data if hasattr(s_resp, "data") else s_resp)]
        if not ids:
            return {"items": []}
        resp = supabase_db.table("chat_history") \
            .select("*") \
            .in_("session_id", ids) \
            .order("created_at", desc=True).limit(limit).execute()
    return {"items": resp.data}
