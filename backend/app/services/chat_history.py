from typing import Any, Dict, Optional
from datetime import datetime, timezone
from backend.app.db.supabase_client import supabase_db

async def record_chat_interaction(
    session_id: str,
    question: str,
    answer: Dict[str, Any],
    answer_mode: str,
    skill: Optional[str] = None
) -> Dict[str, Any]:
    history_data = {
        "session_id": session_id,
        "question": question,
        "answer": answer,
        "skill": skill,
        "answer_mode": answer_mode,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    try:
        response = await supabase_db.save_chat_history(history_data)
        return response
    except Exception as e:
        print(f"Error saving chat history: {e}")
        return {"error": str(e)}

async def get_user_chat_history(user_id: str, limit: int = 20) -> list:
    try:
        return await supabase_db.get_chat_history(user_id, limit)
    except Exception as e:
        print(f"Error retrieving chat history: {e}")
        return []
