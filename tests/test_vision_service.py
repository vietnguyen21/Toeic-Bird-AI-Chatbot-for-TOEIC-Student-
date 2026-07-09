import pytest
from unittest.mock import MagicMock, patch
import pandas as pd
from backend.app.services.vision_service import vision_service

def test_extract_text_image_success():
    # Mock image_to_data to return a dataframe with confidence
    mock_df = pd.DataFrame({
        'text': ['Hello', 'World'],
        'conf': [90, 80]
    })

    with patch('pytesseract.image_to_data', return_value=mock_df), \
         patch('pytesseract.image_to_string', return_value="Hello World"), \
         patch('cv2.imread', return_value=MagicMock()), \
         patch('cv2.cvtColor', return_value=MagicMock()):

        result = vision_service.extract_text("dummy.jpg", "image/jpeg")

        assert result["text"] == "Hello World"
        assert result["confidence"] == 0.85
        assert result["needs_confirmation"] is False

def test_extract_text_image_low_confidence():
    mock_df = pd.DataFrame({
        'text': ['Blurry'],
        'conf': [40]
    })

    with patch('pytesseract.image_to_data', return_value=mock_df), \
         patch('pytesseract.image_to_string', return_value="Blurry"), \
         patch('cv2.imread', return_value=MagicMock()), \
         patch('cv2.cvtColor', return_value=MagicMock()):

        result = vision_service.extract_text("dummy.jpg", "image/jpeg")

        assert result["confidence"] == 0.4
        assert result["needs_confirmation"] is True

def test_extract_text_pdf_success():
    # Mock pdf2image.convert_from_path to return a list of dummy images
    with patch('pdf2image.convert_from_path', return_value=[MagicMock()]), \
         patch('numpy.array', return_value=MagicMock()), \
         patch('cv2.cvtColor', return_value=MagicMock()), \
         patch('pytesseract.image_to_data', return_value=pd.DataFrame({'text': ['PDF'], 'conf': [90]})), \
         patch('pytesseract.image_to_string', return_value="PDF Text"):

        result = vision_service.extract_text("dummy.pdf", "application/pdf")

        assert "PDF Text" in result["text"]
        assert result["confidence"] == 0.9
        assert result["needs_confirmation"] is False
