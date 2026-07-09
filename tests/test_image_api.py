import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock
from backend.app.main import app # Assuming app is defined here
from backend.app.api.routes.images import router as image_router

# If main.py doesn't have the router included, we might need to mock it or
# the test might fail if we use the app.
# For these tests, we'll use a separate app instance with the image router.
from fastapi import FastAPI
test_app = FastAPI()
test_app.include_router(image_router)
client = TestClient(test_app)

def test_process_image_success():
    with patch('backend.app.api.routes.images.vision_service.extract_text') as mock_ocr, \
         patch('backend.app.api.routes.images.chat_service.get_chat_response', new_callable=AsyncMock) as mock_chat:

        mock_ocr.return_value = {
            "text": "Sample Homework Text",
            "confidence": 0.9,
            "needs_confirmation": False
        }
        mock_chat.return_value = {
            "answer": "The answer is 42",
            "structured": {"answer": "42"},
            "source": "Cloud"
        }

        # Create a fake file
        file_content = b"fake image data"
        files = {"image_file": ("test.jpg", file_content, "image/jpeg")}
        data = {"user_id": "user_123", "mode": "auto"}

        response = client.post("/", files=files, data=data)

        assert response.status_code == 200
        res_data = response.json()
        assert res_data["extracted_text"] == "Sample Homework Text"
        assert res_data["answer"] == "The answer is 42"

def test_process_image_invalid_mime():
    files = {"image_file": ("test.txt", b"text", "text/plain")}
    data = {"user_id": "user_123"}
    response = client.post("/", files=files, data=data)
    assert response.status_code == 415
