import hashlib
import re
from dataclasses import dataclass

from app.services.pii_detection import PIIDetection


@dataclass(frozen=True)
class AnonymisationMapping:
    original: str
    replacement: str
    entity_type: str


class AnonymisationService:
    def __init__(self, encryption_key: str = "default-key-change-in-production"):
        self._key = encryption_key.encode()
        self._pseudonym_cache: dict[str, str] = {}

    def anonymise(self, text: str, detections: list[PIIDetection]) -> tuple[str, list[AnonymisationMapping]]:
        if not detections:
            return text, []

        sorted_detections = sorted(detections, key=lambda d: d.start, reverse=True)
        mappings = []

        for det in sorted_detections:
            replacement = self._get_replacement(det)
            text = text[:det.start] + replacement + text[det.end:]
            mappings.append(AnonymisationMapping(
                original=det.text,
                replacement=replacement,
                entity_type=det.entity_type,
            ))

        return text, mappings

    def _get_replacement(self, detection: PIIDetection) -> str:
        key = f"{detection.entity_type}:{detection.text}"
        if key in self._pseudonym_cache:
            return self._pseudonym_cache[key]

        if detection.entity_type == "PERSON":
            replacement = self._consistent_pseudonym(detection.text, "PATIENT")
        elif detection.entity_type == "AADHAAR":
            replacement = self._format_preserving_encrypt(detection.text)
        elif detection.entity_type == "PAN":
            replacement = self._format_preserving_encrypt(detection.text)
        elif detection.entity_type == "PHONE_IN":
            replacement = self._format_preserving_encrypt(detection.text)
        elif detection.entity_type == "EMAIL":
            replacement = self._redact(detection.entity_type)
        elif detection.entity_type == "ORG":
            replacement = self._consistent_pseudonym(detection.text, "ORG")
        elif detection.entity_type == "GPE":
            replacement = self._generalise_location(detection.text)
        else:
            replacement = self._redact(detection.entity_type)

        self._pseudonym_cache[key] = replacement
        return replacement

    def _consistent_pseudonym(self, text: str, prefix: str) -> str:
        digest = hashlib.sha256(f"{self._key}:{text}".encode()).hexdigest()[:8]
        idx = int(digest, 16) % 10000
        return f"[{prefix}-{idx:04d}]"

    def _format_preserving_encrypt(self, text: str) -> str:
        digits = re.sub(r"\D", "", text)
        if not digits:
            return self._redact("ID")
        digest = hashlib.sha256(f"{self._key}:{text}".encode()).hexdigest()
        fake_digits = "".join(str(int(c, 16) % 10) for c in digest[:len(digits)])
        result = ""
        digit_idx = 0
        for ch in text:
            if ch.isdigit():
                result += fake_digits[digit_idx]
                digit_idx += 1
            else:
                result += ch
        return result

    def _generalise_location(self, text: str) -> str:
        return "[DISTRICT-LEVEL]"

    def _redact(self, entity_type: str) -> str:
        return f"[ANON-{entity_type}]"
