import cv2
import pytesseract
import pdf2image
import numpy as np
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

class VisionService:
    def __init__(self, confidence_threshold: float = 0.7):
        self.confidence_threshold = confidence_threshold
        # Use eng and vie languages for Tesseract
        self.tesseract_config = "-l eng+vie"

    def extract_text(self, file_path: str, mime_type: str) -> Dict[str, Any]:
        logger.info(f"OCR start: {file_path} ({mime_type})")
        try:
            if mime_type == "application/pdf":
                result = self._process_pdf(file_path)
            else:
                result = self._process_image(file_path)
            logger.info(f"OCR done: {len(result['text'])} chars, confidence={result['confidence']:.2f}")
            return result
        except Exception as e:
            logger.error(f"OCR processing failed for {file_path}: {e}")
            return {
                "text": "",
                "confidence": 0.0,
                "needs_confirmation": True,
                "error": str(e)
            }

    def _process_image(self, file_path: str) -> Dict[str, Any]:
        """
        Processes a single image and calculates average confidence.
        """
        image = cv2.imread(file_path)
        if image is None:
            raise ValueError(f"Could not read image from path: {file_path}")

        # Convert to grayscale for better OCR
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Get detailed OCR data including confidence
        data = pytesseract.image_to_data(gray, lang="eng+vie", output_type=pytesseract.Output.DATAFRAME)

        # Filter out rows where confidence is -1 (empty or non-text regions)
        confidences = data[data.conf != -1].conf

        if confidences.empty:
            avg_confidence = 0.0
            text = ""
        else:
            avg_confidence = float(confidences.mean()) / 100.0
            text = pytesseract.image_to_string(gray, lang="eng+vie").strip()

        logger.info(f"OCR text:\n{text}")
        return {
            "text": text,
            "confidence": avg_confidence,
            "needs_confirmation": bool(avg_confidence < self.confidence_threshold)
        }

    def _process_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Converts PDF to images and processes each page.
        """
        pages = pdf2image.convert_from_path(file_path)
        logger.info(f"OCR PDF: {len(pages)} pages")

        full_text = []
        all_confidences = []

        for i, page in enumerate(pages):
            # Convert PIL image to OpenCV format
            import numpy as np
            from PIL import Image
            img_array = np.array(page)
            # PIL is RGB, CV2 is BGR
            cv_image = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

            # Save temporary image for _process_image or process directly
            # To avoid saving, we can refactor _process_image to accept arrays
            result = self._process_image_array(cv_image)

            full_text.append(result["text"])
            all_confidences.append(result["confidence"])

        avg_confidence = np.mean(all_confidences) if all_confidences else 0.0
        combined_text = "\n\n".join(full_text).strip()

        return {
            "text": combined_text,
            "confidence": avg_confidence,
            "needs_confirmation": bool(avg_confidence < self.confidence_threshold)
        }

    def _process_image_array(self, image: np.ndarray) -> Dict[str, Any]:
        """
        Internal method to process an image array instead of a file path.
        """
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        data = pytesseract.image_to_data(gray, lang="eng+vie", output_type=pytesseract.Output.DATAFRAME)
        confidences = data[data.conf != -1].conf

        if confidences.empty:
            avg_confidence = 0.0
            text = ""
        else:
            avg_confidence = float(confidences.mean()) / 100.0
            text = pytesseract.image_to_string(gray, lang="eng+vie").strip()

        logger.info(f"OCR page text: {text[:200]}")
        return {
            "text": text,
            "confidence": avg_confidence,
            "needs_confirmation": bool(avg_confidence < self.confidence_threshold)
        }

vision_service = VisionService()
