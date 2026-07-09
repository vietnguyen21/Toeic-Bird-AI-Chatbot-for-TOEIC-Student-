from fastapi import APIRouter, Depends
from typing import Dict, Any

from backend.app.core.auth import get_current_user
from backend.app.db.supabase_client import supabase_db

router = APIRouter()


@router.get("/", tags=["Memory"])
async def get_memory(
    user: Dict[str, Any] = Depends(get_current_user),
):
    user_id = user["user_id"]
    resp = supabase_db.table("learning_memory") \
        .select("*") \
        .eq("user_id", user_id) \
        .order("importance", desc=True) \
        .limit(50) \
        .execute()
    return {"items": resp.data}
