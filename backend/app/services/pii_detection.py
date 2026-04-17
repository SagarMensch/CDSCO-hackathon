import re
from dataclasses import dataclass

from app.core.config import get_settings


@dataclass(frozen=True)
class PIIDetection:
    entity_type: str
    text: str
    start: int
    end: int
    confidence: float
    detection_method: str


PII_PATTERNS: dict[str, re.Pattern] = {
    "AADHAAR": re.compile(r"\b\d{4}\s\d{4}\s\d{4}\b"),
    "PAN": re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),
    "PHONE_IN": re.compile(r"\b(?:\+91|0)\d{10}\b"),
    "EMAIL": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),
    "DOB": re.compile(r"\b\d{2}[/-]\d{2}[/-]\d{4}\b"),
    "IP_ADDRESS": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "MRN": re.compile(r"\b(?:MRN|mrn|Medical Record)[:\s]*(\w+)\b"),
}


class PIIDetectionService:
    def __init__(self):
        self._settings = get_settings()
        self._ner_pipeline = None

    def _ensure_ner(self):
        if self._ner_pipeline is None:
            import spacy
            self._ner_pipeline = spacy.load(self._settings.SPACY_MODEL)

    def detect_regex(self, text: str) -> list[PIIDetection]:
        detections = []
        for entity_type, pattern in PII_PATTERNS.items():
            for match in pattern.finditer(text):
                detections.append(PIIDetection(
                    entity_type=entity_type,
                    text=match.group(),
                    start=match.start(),
                    end=match.end(),
                    confidence=1.0,
                    detection_method="regex",
                ))
        return detections

    def detect_ner(self, text: str) -> list[PIIDetection]:
        self._ensure_ner()
        doc = self._ner_pipeline(text)
        detections = []
        target_labels = {"PERSON", "ORG", "GPE"}
        for ent in doc.ents:
            if ent.label_ in target_labels:
                detections.append(PIIDetection(
                    entity_type=ent.label_,
                    text=ent.text,
                    start=ent.start_char,
                    end=ent.end_char,
                    confidence=ent._.confidence if hasattr(ent._, "confidence") else 0.8,
                    detection_method="ner",
                ))
        return detections

    def detect_all(self, text: str) -> list[PIIDetection]:
        regex_results = self.detect_regex(text)
        ner_results = self.detect_ner(text)
        all_detections = regex_results + ner_results
        return self._deduplicate(all_detections)

    def _deduplicate(self, detections: list[PIIDetection]) -> list[PIIDetection]:
        sorted_dets = sorted(detections, key=lambda d: (d.start, -d.confidence))
        result = []
        last_end = -1
        for det in sorted_dets:
            if det.start >= last_end:
                result.append(det)
                last_end = det.end
        return result
