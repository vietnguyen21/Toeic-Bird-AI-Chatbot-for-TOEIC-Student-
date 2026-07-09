import os
import logging
from supabase import create_client, Client
from typing import Any, Dict, List, Optional
from backend.app.core.config import settings
from backend.app.db.local_db import local_db

logger = logging.getLogger(__name__)

USE_LOCAL = os.environ.get("USE_LOCAL_DB", "false").lower() == "true"


def _load_env_file(file_path: str) -> dict:
    env = {}
    try:
        with open(file_path) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip("'").strip('"')
    except FileNotFoundError:
        pass
    return env


def _get_supabase_key() -> str:
    key = settings.SUPABASE_SERVICE_KEY or settings.SUPABASE_ANON_KEY
    if key:
        return key
    env = _load_env_file(".env") or _load_env_file(".env.example")
    return env.get("SUPABASE_SERVICE_KEY") or env.get("SUPABASE_ANON_KEY") or ""


def _get_supabase_url() -> str:
    if settings.SUPABASE_URL:
        return settings.SUPABASE_URL
    env = _load_env_file(".env") or _load_env_file(".env.example")
    return env.get("SUPABASE_URL") or ""


class SupabaseManager:
    def __init__(self):
        self.supabase_available = False
        self.client: Optional[Client] = None
        self.storage = None

        if not USE_LOCAL:
            url = _get_supabase_url()
            key = _get_supabase_key()
            if url and key and key.startswith("eyJ"):
                try:
                    self.client = create_client(url, key)
                    self.storage = self.client.storage
                    self.supabase_available = True
                    logger.info("Supabase client initialized")
                    try:
                        test = self.client.table("user_profiles").select("user_code").limit(1).execute()
                        logger.info("Supabase connection verified")
                    except Exception as e:
                        self.supabase_available = False
                        logger.warning(f"Supabase connection test failed, using local DB: {e}")
                except Exception as e:
                    logger.warning(f"Supabase unavailable, using local DB: {e}")
            else:
                logger.warning("Supabase key missing/invalid, using local DB")

    def table(self, name: str):
        if self.supabase_available:
            return self.client.table(name)
        return local_db.table(name)

    def rpc(self, name: str, params: Dict[str, Any]):
        if self.supabase_available:
            return self.client.rpc(name, params)
        return local_db.rpc(name, params)

    async def get_user_profile(self, user_code: str) -> Optional[Dict[str, Any]]:
        if self.supabase_available:
            response = self.client.table("user_profiles").select("*").eq("user_code", user_code).maybe_single().execute()
            return response.data
        resp = local_db.table("user_profiles").select("*").eq("user_code", user_code).maybe_single().execute()
        return resp.data

    async def upsert_user_profile(self, profile_data: Dict[str, Any]):
        return self.table("user_profiles").upsert(profile_data).execute()

    async def save_chat_history(self, history_data: Dict[str, Any]):
        return self.table("chat_history").insert(history_data).execute()

    async def get_chat_history(self, user_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        s_resp = self.table("sessions").select("id").eq("user_id", user_id).execute()
        session_ids = [s["id"] for s in (s_resp.data if hasattr(s_resp, "data") else s_resp)]
        if not session_ids:
            return []
        resp = self.table("chat_history").select("*").in_("session_id", session_ids).order("created_at", desc=True).limit(limit).execute()
        return resp.data

    async def save_learning_memory(self, memory_data: Dict[str, Any]):
        return self.table("learning_memory").upsert(memory_data).execute()


supabase_db = SupabaseManager()
