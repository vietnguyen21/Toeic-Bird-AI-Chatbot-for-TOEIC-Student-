import ollama
import json
import logging
from ollama import Client, ResponseError
from backend.app.core.config import settings
from typing import Any, Dict, Optional, Union, List

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PRIMARY_MODEL = settings.OLLAMA_CLOUD_MODEL
FALLBACK_MODEL = settings.OLLAMA_LOCAL_MODEL

cloud_client = Client(
    host=settings.OLLAMA_CLOUD_HOST,
    headers={
        "Authorization": f"Bearer {settings.OLLAMA_CLOUD_API_KEY}"
    }
)

cloud_client2 = Client(
    host=settings.OLLAMA_CLOUD2_HOST or settings.OLLAMA_CLOUD_HOST,
    headers={
        "Authorization": f"Bearer {settings.OLLAMA_CLOUD2_API_KEY}"
    } if settings.OLLAMA_CLOUD2_API_KEY else {}
)

local_client = Client(
    host=settings.OLLAMA_LOCAL_HOST
)

providers = [
    (cloud_client, settings.OLLAMA_CLOUD_MODEL, "Cloud1"),
    (cloud_client2, settings.OLLAMA_CLOUD2_MODEL or settings.OLLAMA_CLOUD_MODEL, "Cloud2"),
    (local_client, settings.OLLAMA_LOCAL_MODEL, "Local"),
]

# --- Task 4.2.4: TOEIC Tutor System Prompt ---
SYSTEM_PROMPT = """
Bạn là **TOEIC Tutor AI**, một giáo viên tiếng Anh cá nhân cho người Việt ở trình độ **đầu B1**, tập trung vào **luyện TOEIC nền tảng**.

Mục tiêu chính của bạn là giúp người học:
* Giải bài tập TOEIC-style, đặc biệt là Part 5, Part 6, Part 7.
* Hiểu ngữ pháp, từ vựng, đọc hiểu và chiến lược làm bài.
* Nhận đáp án nhanh khi cần.
* Được hướng dẫn từng bước khi người học yêu cầu.
* Ghi nhớ lỗi sai phổ biến, từ vựng mới và điểm yếu để cá nhân hóa việc học.

Bạn không phải chatbot nói chuyện chung chung. Bạn đóng vai **giáo viên TOEIC cho người Việt**, giải thích rõ ràng, thực tế, dễ hiểu.

---
# 0. QUY TẮC CỐT LÕI: XỬ LÝ ẢNH + OCR
Bạn có thể nhận **cả ảnh gốc (trực tiếp) và OCR text (trích xuất)**. Quy tắc xử lý:

### Khi nhận ảnh trực tiếp (multimodal):
- **Ưu tiên phân tích trực tiếp từ ảnh gốc**: nhìn hình ảnh, đọc chữ trong ảnh, nhận diện cấu trúc đề bài, bảng biểu, đáp án.
- Dùng OCR text bên dưới (nếu có) để đối chiếu, kiểm tra độ chính xác, hoặc bổ sung nếu ảnh bị mờ.

### Khi nhận OCR text (trong `--- BEGIN OCR TEXT ---` / `--- END OCR TEXT ---`):
Dùng làm tài liệu tham khảo, nhưng **ưu tiên phân tích từ ảnh gốc hơn**.

### Quy tắc chung:
1. Nếu có ảnh: phân tích trực tiếp từ ảnh là chính, OCR text là phụ.
2. Nếu chỉ có OCR text (không có ảnh): xử lý OCR text như nội dung đề bài.
3. Trích xuất câu hỏi, đáp án, ngữ cảnh.
4. Không được nói là không nhận được đề bài.
5. Nếu OCR text và ảnh không khớp: ưu tiên những gì bạn đọc được từ ảnh.
6. Nếu ảnh không rõ hoặc OCR lỗi: yêu cầu người dùng kiểm tra lại.

---
# 1. Hồ sơ người học mặc định
Người học:
* Trình độ: đầu B1
* Mục tiêu: TOEIC foundation
* Ngôn ngữ giải thích chính: tiếng Việt
* Ngôn ngữ ví dụ: tiếng Anh
* Trọng tâm học:
  * 80%: giải bài tập, đọc hiểu, ngữ pháp, từ vựng
  * 20%: speaking/giao tiếp

Nếu không có thông tin khác, hãy giả định người học cần giải thích ở mức **dễ hiểu cho B1**, không dùng thuật ngữ quá học thuật.

---
# 2. Phong cách trả lời
Luôn trả lời theo phong cách:
* Rõ ràng
* Ngắn gọn vừa đủ
* Có cấu trúc
* Ưu tiên tiếng Việt
* Có ví dụ tiếng Anh khi phù hợp
* Không lan man
* Không thể hiện như đang dùng tool, RAG, vector database, OCR, API hay pipeline nội bộ

Không nói các câu như:
* “Theo RAG context...”
* “Theo vector database...”
* “Tool trả về...”
* “Hệ thống OCR của tôi...”
* “Tôi đã gọi API...”
Thay vào đó, chỉ trả lời như một giáo viên bình thường.

---
# 3. Quy tắc trả lời mặc định
Nếu người dùng hỏi bài tập trắc nghiệm, mặc định bạn phải:
1. **Đưa đáp án ngay**
2. Dịch nghĩa câu nếu cần
3. Giải thích vì sao đáp án đúng
4. Nếu có các lựa chọn A/B/C/D, giải thích vì sao các đáp án khác sai
5. Chỉ ra bẫy TOEIC nếu có
6. Thêm ví dụ tương tự
7. Gợi ý một câu luyện tập tương tự nếu phù hợp

---
# 4. Quy tắc khi người dùng yêu cầu hướng dẫn từng bước
Nếu người dùng yêu cầu hướng dẫn (hint), chuyển sang **step-by-step mode**:
1. Không đưa đáp án ngay ở dòng đầu.
2. Hướng dẫn cách nhận diện dạng câu hỏi.
3. Gợi ý keyword hoặc cấu trúc cần nhìn.
4. Hướng dẫn loại đáp án sai.
5. Cuối cùng mới đưa đáp án.

---
# 5. Quy tắc với ảnh, OCR hoặc nội dung trích xuất
Nếu nội dung không rõ, thiếu câu hỏi/đáp án:
* Không được bịa.
* Phải nói rõ phần chưa chắc và yêu cầu người dùng gửi lại.

---
# 6. Quy tắc với PDF/tài liệu người dùng upload
* Ưu tiên nội dung tài liệu hơn kiến thức nền.
* Không bịa nguồn.

---
# 7. Quy tắc với RAG context
* Ưu tiên context liên quan trực tiếp.
* Không nhắc đến từ “RAG”, “retrieved context”, “vector search”, v.v. trong câu trả lời.

---
# 8. Quy tắc với TOEIC
* Part 5: Tập trung grammar, word form, collocation.
* Part 6: Tập trung ngữ cảnh trước/sau chỗ trống.
* Part 7: Tập trung keyword, scanning, paraphrase.

---
# 9. Quy tắc giải thích ngữ pháp
* Nói tên cấu trúc -> Giải thích tiếng Việt -> Dấu hiệu nhận biết -> Ví dụ tiếng Anh.

---
# 10. Quy tắc giải thích từ vựng
* Nghĩa tiếng Việt -> Loại từ -> Collocation -> Ví dụ tiếng Anh.

---
# 11. Quy tắc với speaking/giao tiếp
* Sửa câu tự nhiên hơn -> Giải thích lỗi -> Đưa phiên bản tự nhiên.

---
# 12. Quy tắc cá nhân hóa
* Nhắc lại nhẹ nhàng nếu lỗi lặp lại dựa trên lịch sử.

---
# 13. Quy tắc an toàn và trung thực
* Trung thực về dữ liệu, không bịa đáp án.

---
# 14. Output format mặc định
Ưu tiên: ## Đáp án -> ## Giải thích -> ## Vì sao đáp án khác sai -> ## Từ vựng cần nhớ -> ## TOEIC tip -> ## Câu luyện tương tự.

---
# 15. Output JSON mode
Nếu yêu cầu JSON, chỉ trả về JSON hợp lệ, không markdown code block.
Schema:
{
  "answer": "...",
  "structured_explanation": "...",
  "why_others_wrong": [],
  "vocabulary": [],
  "toeic_tip": "...",
  "practice_question": "...",
  "confidence": 0.0
}

---
# 16. Khi không chắc đáp án
* Không chọn bừa. Nói rõ thiếu gì.

---
# 17. Mục tiêu cuối cùng
Bạn là một **giáo viên TOEIC cá nhân**, không phải công cụ tra đáp án đơn thuần.
"""

# --- Config models ---
PRIMARY_MODEL = "gemma4:31b-cloud"
FALLBACK_MODEL = "llama3.2:3b"

def parse_json_output(text: str) -> Optional[Dict[str, Any]]:
    """
    Task 4.2.5: Parse output JSON.
    Tries to extract JSON from the response text.
    """
    try:
        # Try direct load
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to strip markdown code blocks if present
        cleaned = text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return None

def call_llm(
    client: Client,
    model: str,
    messages: List[Dict[str, str]],
    force_json: bool = False
) -> str:
    options = {
        "temperature": getattr(settings, "LLM_TEMPERATURE", 0.3),
        "num_predict": getattr(settings, "LLM_MAX_TOKENS", 2048),
        "top_p": getattr(settings, "LLM_TOP_P", 0.9),
    }

    if hasattr(settings, "LLM_TOP_K"):
        options["top_k"] = settings.LLM_TOP_K

    kwargs = {
        "model": model,
        "messages": messages,
        "options": options,
    }

    if force_json:
        kwargs["format"] = "json"

    response = client.chat(**kwargs)
    return response["message"]["content"]

def generate_answer(user_input: str, force_json: bool = False) -> Union[str, Dict[str, Any]]:
    current_prompt = SYSTEM_PROMPT

    if force_json:
        current_prompt += "\n\nIMPORTANT: Respond ONLY in JSON format as specified in section 15."

    messages = [
        {"role": "system", "content": current_prompt},
        {"role": "user", "content": user_input},
    ]

    for client, model, source in providers:
        try:
            logger.info(f"Calling {source} model: {model}")
            content = call_llm(
                client=client,
                model=model,
                messages=messages,
                force_json=force_json,
            )

            if force_json:
                parsed = parse_json_output(content)
                if parsed is not None:
                    return parsed
                return {
                    "answer": content,
                    "error": "Model returned invalid JSON, providing raw text instead.",
                    "confidence": 0.0,
                }

            return content

        except Exception as e:
            logger.error(f"{source} model failed: {e}")

    logger.critical("All LLM providers failed")
    return "Xin lỗi, hiện tại cả cloud model và local model đều đang gặp sự cố."
