from app.services.chunking import ChunkingService
from app.services.pii_detection import PIIDetectionService


def test_chunking_service_splits_text():
    service = ChunkingService()
    text = "Section 1 Introduction\n\n" + ("word " * 600) + "\n\nSection 2 Methods\n\n" + ("word " * 600)
    chunks = service.chunk_document(text)
    assert len(chunks) > 1
    for chunk in chunks:
        assert chunk.content
        assert chunk.chunk_index >= 0


def test_pii_regex_detection():
    service = PIIDetectionService()
    text = "Patient Aadhaar: 1234 5678 9012 and PAN: ABCDE1234F called from +919876543210"
    detections = service.detect_regex(text)
    entity_types = [d.entity_type for d in detections]
    assert "AADHAAR" in entity_types
    assert "PAN" in entity_types
    assert "PHONE_IN" in entity_types


def test_pii_no_false_positives():
    service = PIIDetectionService()
    text = "The drug was administered at 5mg per day for 14 days."
    detections = service.detect_regex(text)
    assert len(detections) == 0
