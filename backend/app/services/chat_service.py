import json
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from backend.app.db.supabase_client import supabase_db
from backend.app.services.llm_service import llm_service
from backend.app.services.retriever_service import retrieve_search
from backend.app.llm.base import SYSTEM_PROMPT
from backend.app.llm.memory_prompt import (
    MEMORY_EXTRACTION_PROMPT,
    MEMORY_SUMMARY_TEMPLATE,
    CONVERSATION_SUMMARY_PROMPT,
    STATE_EXTRACTION_PROMPT,
)

logger = logging.getLogger(__name__)

WINDOW_SIZE = 5

class ChatService:
    async def get_chat_response(
        self,
        user_id: str,
        message: str,
        mode: str = "auto",
        document_id: Optional[str] = None,
        image_text: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        session_info = await self._fetch_session(session_id)

        recent_history = await self._fetch_recent_history(session_id, limit=WINDOW_SIZE)

        retrieval_parts = [image_text, message] + [h.get("question", "") for h in recent_history]
        retrieval_text = " ".join(filter(None, retrieval_parts))
        context_chunks = await self._retrieve_context(retrieval_text, user_id, document_id)

        memory_summary = await self._build_memory_summary(user_id)

        system_instructions = f"{SYSTEM_PROMPT}\n\nMode: {mode}."

        if memory_summary:
            system_instructions += f"\n\n{MEMORY_SUMMARY_TEMPLATE.format(memory_summary=memory_summary)}"

        if session_info:
            conv_summary = session_info.get("summary")
            state = session_info.get("state")
            if conv_summary:
                system_instructions += f"\n\nConversation Summary:\n{conv_summary}"
            if state and state != "{}":
                try:
                    parsed = json.loads(state) if isinstance(state, str) else state
                    parts = []
                    if parsed.get("current_action"):
                        parts.append(f"Current action: {parsed['current_action']}")
                    if parsed.get("topics"):
                        parts.append(f"Topics: {', '.join(parsed['topics'])}")
                    if parsed.get("current_vocab"):
                        parts.append(f"Vocabulary: {', '.join(parsed['current_vocab'])}")
                    if parsed.get("current_skill"):
                        parts.append(f"Skill: {parsed['current_skill']}")
                    if parsed.get("toeic_part"):
                        parts.append(f"TOEIC Part: {parsed['toeic_part']}")
                    if parts:
                        system_instructions += "\n\nCurrent State:\n" + "\n".join(parts)
                except Exception:
                    pass

        if context_chunks:
            ctx = "\n---\n".join(c.get("chunk_text", "") for c in context_chunks)
            system_instructions += f"\n\nContext from vector database:\n{ctx}"

        messages: List[Dict[str, str]] = [
            {"role": "system", "content": system_instructions},
        ]

        for h in recent_history:
            messages.append({"role": "user", "content": h.get("question", "")})
            answer_data = h.get("answer", {})
            if isinstance(answer_data, dict):
                answer_text = answer_data.get("answer", json.dumps(answer_data, ensure_ascii=False))
            else:
                answer_text = str(answer_data)
            messages.append({"role": "assistant", "content": answer_text})

        if image_text:
            user_content = (
                f"--- BEGIN CONTENT FROM IMAGE ---\n"
                f"[OCR_FROM_IMAGE]:\n{image_text}\n"
                f"--- END CONTENT FROM IMAGE ---\n\n"
                f"USER_INSTRUCTION: {message or 'Giải bài tập TOEIC này.'}"
            )
        else:
            user_content = message
        messages.append({"role": "user", "content": user_content})

        llm_response, source = await llm_service.generate_answer(
            messages, mode=mode, force_json=False
        )

        if isinstance(llm_response, dict):
            primary_answer = llm_response.get("answer", "")
            structured = llm_response
            if "structured_explanation" not in structured:
                structured["structured_explanation"] = "No structured explanation provided."
        else:
            primary_answer = llm_response
            structured = llm_service.parse_llm_output(llm_response)

        await self._extract_and_save_memory(user_id, message, image_text, primary_answer)
        await self._save_history(user_id, message, image_text, structured, mode, session_id)

        if session_id:
            await self._update_session_context(
                user_id, session_id, recent_history, message, primary_answer, session_info
            )

        return {
            "answer": primary_answer,
            "structured": structured,
            "source": source,
        }

    async def _fetch_session(self, session_id: Optional[str]) -> Optional[Dict[str, Any]]:
        if not session_id:
            return None
        try:
            resp = supabase_db.table("sessions") \
                .select("summary, state, title") \
                .eq("id", session_id) \
                .maybe_single() \
                .execute()
            return resp.data if hasattr(resp, "data") else resp
        except Exception as e:
            logger.warning(f"Failed to fetch session: {e}")
            return None

    async def _fetch_recent_history(self, session_id: Optional[str], limit: int = WINDOW_SIZE) -> list:
        if not session_id:
            return []
        try:
            resp = supabase_db.table("chat_history") \
                .select("question, answer, extracted_text, created_at") \
                .eq("session_id", session_id) \
                .order("created_at", desc=True) \
                .limit(limit) \
                .execute()
            data = resp.data if hasattr(resp, "data") else resp
            return list(reversed(data))
        except Exception as e:
            logger.warning(f"Failed to fetch recent history: {e}")
            return []

    async def _update_session_context(
        self, user_id: str, session_id: str,
        recent_history: list, question: str, answer: str,
        session_info: Optional[Dict[str, Any]],
    ):
        try:
            old_summary = (session_info or {}).get("summary") or "Không có lịch sử trước đó."

            summary_messages = [
                {"role": "system", "content": CONVERSATION_SUMMARY_PROMPT.format(
                    old_summary=old_summary,
                    user_question=question,
                    tutor_answer=answer[:500],
                )},
            ]
            summary_resp, _ = await llm_service.generate_answer(summary_messages, mode="auto", force_json=False)
            new_summary = summary_resp if isinstance(summary_resp, str) else str(summary_resp)

            chat_text = "\n".join(
                f"User: {h.get('question', '')}\nTutor: {self._extract_answer_text(h.get('answer', {}))[:200]}"
                for h in recent_history[-3:]
            )
            state_messages = [
                {"role": "system", "content": STATE_EXTRACTION_PROMPT.format(
                    conversation=chat_text + f"\nUser: {question}\nTutor: {answer[:300]}"
                )},
            ]
            state_resp, _ = await llm_service.generate_answer(state_messages, mode="auto", force_json=True)
            new_state = state_resp if isinstance(state_resp, dict) else {}

            supabase_db.table("sessions") \
                .update({"summary": new_summary[:1000], "state": json.dumps(new_state), "updated_at": datetime.now(timezone.utc).isoformat()}) \
                .eq("id", session_id) \
                .execute()
        except Exception as e:
            logger.warning(f"Failed to update session context: {e}")

    def _extract_answer_text(self, answer_data: Any) -> str:
        if isinstance(answer_data, dict):
            return answer_data.get("answer", json.dumps(answer_data, ensure_ascii=False))
        return str(answer_data)

    async def _retrieve_context(self, text: str, user_id: str, document_id: Optional[str]) -> list:
        if not text or not text.strip():
            return []
        try:
            return retrieve_search(text=text, owner_type=None, user_id=user_id, document_id=document_id)
        except Exception as e:
            logger.warning(f"Retrieval failed: {e}")
            return []

    async def _build_memory_summary(self, user_id: str) -> Optional[str]:
        try:
            resp = supabase_db.table("learning_memory") \
                .select("*") \
                .eq("user_id", user_id) \
                .order("importance", desc=True) \
                .limit(30) \
                .execute()
            rows = resp.data
            if not rows:
                return None

            vocab = [r["content"] for r in rows if r["memory_type"] == "vocabulary"]
            grammar = [r["content"] for r in rows if r["memory_type"] == "grammar_error"]
            weak = [r["content"] for r in rows if r["memory_type"] == "weak_skill"]
            prefs = [r["content"] for r in rows if r["memory_type"] == "preference"]

            parts = []
            if vocab:
                items = [f"- {v.get('word', '')} ({v.get('meaning', '')})" for v in vocab[:10]]
                parts.append("Từ vựng đã học:\n" + "\n".join(items))
            if grammar:
                items = [f"- {g.get('point', g)}" for g in grammar[:5]]
                parts.append("Ngữ pháp cần ôn:\n" + "\n".join(items))
            if weak:
                items = [f"- {w.get('skill', w)}" for w in weak[:5]]
                parts.append("Kỹ năng yếu:\n" + "\n".join(items))
            if prefs:
                items = [f"- {p.get('preference', p)}" for p in prefs[:3]]
                parts.append("Sở thích học:\n" + "\n".join(items))

            return "\n\n".join(parts) if parts else None
        except Exception as e:
            logger.warning(f"Failed to build memory summary: {e}")
            return None

    async def _extract_and_save_memory(
        self, user_id: str, question: str, image_text: Optional[str], answer: str
    ):
        try:
            conversation = f"User: {question}\n"
            if image_text:
                conversation += f"[Image content]: {image_text}\n"
            conversation += f"Tutor: {answer[:1000]}"

            extract_messages = [
                {"role": "system", "content": MEMORY_EXTRACTION_PROMPT},
                {"role": "user", "content": f"Extract memories from this conversation:\n\n{conversation}"},
            ]

            result, _ = await llm_service.generate_answer(
                extract_messages, mode="auto", force_json=True
            )

            memories = []
            if isinstance(result, dict):
                memories = result.get("memories", [])
            elif isinstance(result, str):
                import json, re
                cleaned = result.strip()
                m = re.search(r"```(?:json)?\s*(.*?)```", cleaned, re.DOTALL)
                if m:
                    cleaned = m.group(1).strip()
                parsed = json.loads(cleaned)
                memories = parsed.get("memories", [])

            for mem in memories:
                supabase_db.table("learning_memory").insert({
                    "user_id": user_id,
                    "memory_type": mem.get("memory_type", "vocabulary"),
                    "content": mem.get("content", {}),
                    "importance": mem.get("importance", 1),
                }).execute()

        except Exception as e:
            logger.warning(f"Memory extraction failed: {e}")

    async def _save_history(
        self, user_id: str, question: str, image_text: Optional[str], answer: dict, mode: str,
        session_id: Optional[str] = None,
    ):
        if not session_id:
            logger.warning("Cannot save history without session_id")
            return
        try:
            input_type = "image" if image_text else "text"
            record = {
                "session_id": session_id,
                "input_type": input_type,
                "question": question,
                "extracted_text": image_text,
                "answer": answer,
                "answer_mode": mode,
            }
            supabase_db.table("chat_history").insert(record).execute()
        except Exception as e:
            logger.warning(f"Failed to save chat history: {e}")


chat_service = ChatService()
