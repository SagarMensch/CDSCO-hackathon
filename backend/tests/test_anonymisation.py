from app.services.anonymisation import AnonymisationService
from app.services.pii_detection import PIIDetection


def test_anonymisation_replaces_pii():
    service = AnonymisationService(encryption_key="test-key")
    detections = [
        PIIDetection(entity_type="PERSON", text="Rahul Sharma", start=0, end=12, confidence=1.0, detection_method="regex"),
        PIIDetection(entity_type="AADHAAR", text="1234 5678 9012", start=20, end=34, confidence=1.0, detection_method="regex"),
    ]
    text = "Rahul Sharma with aadhaar 1234 5678 9012 visited the hospital"
    result, mappings = service.anonymise(text, detections)
    assert "Rahul Sharma" not in result
    assert "1234 5678 9012" not in result
    assert len(mappings) == 2


def test_consistent_pseudonym():
    service = AnonymisationService(encryption_key="test-key")
    name = "Rahul Sharma"
    det = PIIDetection(entity_type="PERSON", text=name, start=0, end=len(name), confidence=1.0, detection_method="regex")
    text1, _ = service.anonymise(name, [det])
    text2, _ = service.anonymise(name, [det])
    assert text1 == text2
