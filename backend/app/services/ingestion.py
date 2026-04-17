from app.core.config import get_settings
from app.services.pii_detection import PIIDetection, PIIDetectionService
from app.services.anonymisation import AnonymisationService


class IngestionService:
    def __init__(self):
        self._settings = get_settings()
        self._pii_service = PIIDetectionService()
        self._anon_service = AnonymisationService()

    def process_text(self, raw_text: str) -> tuple[str, list[PIIDetection]]:
        detections = self._pii_service.detect_all(raw_text)
        anonymised_text, _ = self._anon_service.anonymise(raw_text, detections)
        return anonymised_text, detections

    def extract_pdf(self, file_path: str) -> dict:
        import fitz
        doc = fitz.open(file_path)
        pages = []
        tables = []
        for page_idx, page in enumerate(doc):
            text = page.get_text()
            pages.append({"page_no": page_idx + 1, "text": text})
        doc.close()
        return {"pages": pages, "tables": tables, "total_pages": len(pages)}

    def detect_language(self, text: str) -> str:
        from langdetect import detect
        try:
            return detect(text)
        except Exception:
            return "en"
