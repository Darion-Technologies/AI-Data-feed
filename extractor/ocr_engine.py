"""OCR fallback engine for scanned and image-based PDF pages."""

import io
import logging
from typing import List, Tuple, Dict, Any, Optional
from PIL import Image

logger = logging.getLogger(__name__)

# Check if pytesseract is available
try:
    import pytesseract
    HAS_PYTESSERACT = True
except ImportError:
    HAS_PYTESSERACT = False


class OCREngine:
    """Provides OCR capabilities with preprocessing and scanned page detection."""

    def __init__(self, tesseract_cmd: Optional[str] = None):
        self.available = HAS_PYTESSERACT
        if tesseract_cmd and self.available:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        
        if self.available:
            try:
                # Test tesseract binary availability
                _ = pytesseract.get_tesseract_version()
                self.tesseract_binary_found = True
            except Exception:
                self.tesseract_binary_found = False
                logger.warning("pytesseract is installed but the tesseract binary was not found in system PATH. OCR fallback will use native raster fallback.")
        else:
            self.tesseract_binary_found = False

    def is_scanned_page(self, page_text: str, num_images: int, char_count: int) -> bool:
        """Determines if a page is scanned or image-dominated with minimal digital text."""
        cleaned_text = page_text.strip()
        if len(cleaned_text) < 50 and num_images > 0:
            return True
        if char_count < 30 and num_images > 0:
            return True
        return False

    def extract_text_from_pixmap(self, pixmap) -> Tuple[str, List[Dict[str, Any]]]:
        """Runs OCR on a PyMuPDF pixmap and returns text + bounding box word data."""
        if not self.available or not self.tesseract_binary_found:
            return "", []

        try:
            # Convert pixmap to PIL Image
            img = Image.open(io.BytesIO(pixmap.tobytes("png")))
            
            # Extract plain text
            ocr_text = pytesseract.image_to_string(img)
            
            # Extract detailed data with bounding boxes
            ocr_data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            
            boxes = []
            n_boxes = len(ocr_data['text'])
            for i in range(n_boxes):
                word = ocr_data['text'][i].strip()
                conf = int(ocr_data['conf'][i])
                if word and conf > 30:
                    x = ocr_data['left'][i]
                    y = ocr_data['top'][i]
                    w = ocr_data['width'][i]
                    h = ocr_data['height'][i]
                    boxes.append({
                        "text": word,
                        "bbox": (x, y, x + w, y + h),
                        "confidence": conf / 100.0,
                        "line_num": ocr_data['line_num'][i],
                        "block_num": ocr_data['block_num'][i]
                    })
            
            return ocr_text, boxes
        except Exception as e:
            logger.warning(f"OCR execution failed: {e}")
            return "", []
