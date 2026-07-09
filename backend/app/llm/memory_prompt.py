MEMORY_EXTRACTION_PROMPT = """Analyze this TOEIC tutoring conversation and extract learning memories.

Extract the following types of memories from the conversation:
- vocabulary: New words the user learned or asked about
- grammar_error: Grammar points the user struggled with or was taught
- weak_skill: Skills the user is weak at (e.g., "reading_part_7", "listening_part_2")
- preference: Learning preferences the user expressed (e.g., "prefers_step_by_step", "likes_grammar_focus")

Return a JSON object with this exact structure:
{
  "memories": [
    {
      "memory_type": "vocabulary",
      "content": {"word": "invoice", "meaning": "hóa đơn", "context": "The user asked about this word in a business email"},
      "importance": 2
    }
  ]
}

- importance is 1-5 (5 = most important)
- If no memories found, return {"memories": []}
- Return ONLY valid JSON, no markdown."""

CONVERSATION_SUMMARY_PROMPT = """Summarize the following TOEIC tutoring conversation so far.

Old summary (previous conversation):
{old_summary}

New exchange:
User: {user_question}
Tutor: {tutor_answer}

Write a brief paragraph (2-3 sentences) summarizing the conversation flow — what topics were discussed, what skills were practiced, what level the student is at. Focus on the current session's continuity."""

STATE_EXTRACTION_PROMPT = """Analyze this TOEIC tutoring conversation and extract the current state.

Conversation so far:
{conversation}

Return a JSON object:
{{
  "current_action": "explaining_grammar" | "teaching_vocabulary" | "solving_exercise" | "giving_practice" | "other",
  "topics": ["topic1", "topic2"],
  "current_vocab": ["word1", "word2"],
  "current_skill": "reading" | "listening" | "grammar" | "vocabulary" | null,
  "toeic_part": "5" | "6" | "7" | null
}}

Return ONLY valid JSON, no markdown."""

MEMORY_SUMMARY_TEMPLATE = """Below is a summary of what you already know about this student:

--- LEARNING MEMORY ---
{memory_summary}
--- END LEARNING MEMORY ---

Use this information to personalize your tutoring. For example:
- If they've learned certain vocabulary, use those words in context
- If they have weak skills, focus on explaining those areas
- If they have grammar errors, reinforce the correct usage
- Do NOT mention this memory section explicitly to the student"""
