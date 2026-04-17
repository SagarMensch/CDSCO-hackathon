import re
import uuid
from dataclasses import dataclass, field
from enum import Enum

from app.core.config import get_settings


class InspectionType(str, Enum):
    MANUFACTURING = "manufacturing"
    CLINICAL_TRIAL_SITE = "clinical_trial_site"
    PHARMACOVIGILANCE = "pharmacovigilance"
    BIOEQUIVALENCE = "bioequivalence"


@dataclass
class InspectionObservation:
    category: str
    observation_text: str
    severity: str
    clause_reference: str | None = None
    corrective_action: str | None = None


@dataclass
class InspectionReport:
    id: uuid.UUID
    inspection_type: InspectionType
    site_name: str
    site_address: str
    inspector_name: str
    inspection_date: str
    observations: list[InspectionObservation] = field(default_factory=list)
    summary: str = ""
    overall_compliance: str = ""
    raw_text: str = ""


class InspectionReportGenerator:
    def __init__(self):
        self._settings = get_settings()
        self._ocr_engine = None
        self._trocr_pipeline = None

    def _ensure_ocr(self):
        if self._ocr_engine is not None:
            return
        from paddleocr import PaddleOCR
        self._ocr_engine = PaddleOCR(
            use_angle_cls=True,
            lang="en",
            use_gpu=True,
            show_log=False,
            det_model_dir=None,
            rec_model_dir=None,
        )

    def _ensure_trocr(self):
        if self._trocr_pipeline is not None:
            return
        from transformers import TrOCRProcessor, VisionEncoderDecoderModel
        self._trocr_processor = TrOCRProcessor.from_pretrained("microsoft/trocr-base-handwritten")
        self._trocr_model = VisionEncoderDecoderModel.from_pretrained("microsoft/trocr-base-handwritten")
        self._trocr_pipeline = True

    def extract_text_from_image(self, image_path: str) -> str:
        self._ensure_ocr()
        result = self._ocr_engine.ocr(image_path, cls=True)
        text_parts = []
        for page in result:
            if page is None:
                continue
            for line in page:
                if line and len(line) >= 2:
                    text_parts.append(line[1][0])
        return "\n".join(text_parts)

    def extract_handwritten_text(self, image_path: str) -> str:
        self._ensure_trocr()
        from PIL import Image
        image = Image.open(image_path).convert("RGB")
        pixel_values = self._trocr_processor(image, return_tensors="pt").pixel_values
        generated_ids = self._trocr_model.generate(pixel_values, max_length=512)
        generated_text = self._trocr_processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
        return generated_text

    def extract_text_auto(self, image_path: str) -> str:
        self._ensure_ocr()
        result = self._ocr_engine.ocr(image_path, cls=True)
        printed_text_parts = []
        has_low_confidence = False
        for page in result:
            if page is None:
                continue
            for line in page:
                if line and len(line) >= 2:
                    text, confidence = line[1]
                    printed_text_parts.append(text)
                    if confidence < 0.7:
                        has_low_confidence = True
        printed_text = "\n".join(printed_text_parts)

        if has_low_confidence:
            try:
                handwritten = self.extract_handwritten_text(image_path)
                return printed_text + "\n[HANDWRITTEN SECTION]\n" + handwritten
            except Exception:
                pass

        return printed_text

    def generate_report(self, raw_text: str, inspection_type: InspectionType, metadata: dict | None = None) -> InspectionReport:
        metadata = metadata or {}
        observations = self._extract_observations(raw_text)
        classified = self._classify_severity(observations)
        summary = self._generate_summary(classified, raw_text)
        compliance = self._assess_compliance(classified)

        return InspectionReport(
            id=uuid.uuid4(),
            inspection_type=inspection_type,
            site_name=metadata.get("site_name", "Unknown"),
            site_address=metadata.get("site_address", "Unknown"),
            inspector_name=metadata.get("inspector_name", "Unknown"),
            inspection_date=metadata.get("inspection_date", "Unknown"),
            observations=classified,
            summary=summary,
            overall_compliance=compliance,
            raw_text=raw_text,
        )

    def _extract_observations(self, text: str) -> list[InspectionObservation]:
        observations = []
        patterns = [
            r"(?:Observation|Finding|Deficiency|Non-?compliance)\s*(?:\d+\.?)?\s*:?\s*(.+?)(?=\n(?:Observation|Finding|Deficiency|Non-?compliance|\n\n)|$)",
            r"(?:\d+)\.\s*(?:It (?:was|is) (?:observed|noted|found) that)\s*(.+?)(?=\n\d+\.|$)",
        ]
        for pattern in patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.DOTALL)
            for match in matches:
                obs_text = match.group(1).strip()
                if obs_text:
                    category = self._categorize_observation(obs_text)
                    observations.append(InspectionObservation(
                        category=category,
                        observation_text=obs_text,
                        severity="PENDING",
                    ))
        if not observations:
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            for para in paragraphs:
                if len(para) > 30:
                    category = self._categorize_observation(para)
                    observations.append(InspectionObservation(
                        category=category,
                        observation_text=para,
                        severity="PENDING",
                    ))
        return observations

    def _classify_severity(self, observations: list[InspectionObservation]) -> list[InspectionObservation]:
        critical_keywords = ["contamination", "adulteration", "falsif", "fraud", "death", "serious adverse"]
        major_keywords = ["deviation", "non-compliance", "failure", "violation", "deficiency", "unacceptable"]
        minor_keywords = ["minor", "observation", "suggestion", "recommendation", "improvement"]

        for obs in observations:
            text_lower = obs.observation_text.lower()
            if any(kw in text_lower for kw in critical_keywords):
                obs.severity = "CRITICAL"
            elif any(kw in text_lower for kw in major_keywords):
                obs.severity = "MAJOR"
            elif any(kw in text_lower for kw in minor_keywords):
                obs.severity = "MINOR"
            else:
                obs.severity = "MAJOR"
            obs.clause_reference = self._find_clause_reference(obs.observation_text)
            obs.corrective_action = self._suggest_corrective_action(obs)
        return observations

    def _categorize_observation(self, text: str) -> str:
        categories = {
            "Documentation": ["document", "record", "log", "sop", "batch record", "certificate"],
            "Facility": ["premises", "building", "sanitation", "hygiene", "cleaning", "pest control"],
            "Equipment": ["equipment", "instrument", "calibrat", "maintenan", "qualif"],
            "Production": ["manufactur", "process", "batch", "compounding", "packaging", "labeling"],
            "Quality Control": ["test", "analysis", "specification", "stability", "validation", "sample"],
            "Personnel": ["staff", "training", "qualification", "gowning", "health check"],
            "Storage": ["storage", "temperature", "warehouse", "cold chain", "distribution"],
        }
        text_lower = text.lower()
        for category, keywords in categories.items():
            if any(kw in text_lower for kw in keywords):
                return category
        return "General"

    def _find_clause_reference(self, text: str) -> str | None:
        clause_patterns = [
            r"(?:Schedule\s+[MYW])",
            r"(?:Rule\s+\d+)",
            r"(?:Section\s+\d+(?:\.\d+)*)",
            r"(?:Clause\s+\d+(?:\.\d+)*)",
            r"(?:21\s*CFR\s*[\d.]+)",
        ]
        for pattern in clause_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group()
        return None

    def _suggest_corrective_action(self, obs: InspectionObservation) -> str:
        action_map = {
            "Documentation": "Implement document management SOP; conduct training on record-keeping requirements",
            "Facility": "Schedule facility maintenance; update cleaning SOPs; conduct environmental monitoring",
            "Equipment": "Perform equipment qualification/calibration; update maintenance schedules",
            "Production": "Review and revise manufacturing process; implement in-process controls",
            "Quality Control": "Strengthen QC testing protocols; validate analytical methods",
            "Personnel": "Conduct GMP training; update personnel qualification records",
            "Storage": "Review storage conditions; implement temperature monitoring systems",
        }
        return action_map.get(obs.category, "Review and implement corrective and preventive actions (CAPA)")

    def _generate_summary(self, observations: list[InspectionObservation], raw_text: str) -> str:
        if not observations:
            return "No observations recorded during inspection."
        by_severity = {"CRITICAL": [], "MAJOR": [], "MINOR": []}
        for obs in observations:
            by_severity.get(obs.severity, by_severity["MAJOR"]).append(obs)
        parts = [f"Inspection conducted with {len(observations)} total observations:"]
        for severity in ["CRITICAL", "MAJOR", "MINOR"]:
            count = len(by_severity[severity])
            if count:
                parts.append(f"  {severity}: {count}")
        by_category: dict[str, int] = {}
        for obs in observations:
            by_category[obs.category] = by_category.get(obs.category, 0) + 1
        parts.append("Categories: " + ", ".join(f"{k} ({v})" for k, v in sorted(by_category.items())))
        return "\n".join(parts)

    def _assess_compliance(self, observations: list[InspectionObservation]) -> str:
        if not observations:
            return "COMPLIANT"
        critical_count = sum(1 for o in observations if o.severity == "CRITICAL")
        major_count = sum(1 for o in observations if o.severity == "MAJOR")
        if critical_count > 0:
            return "NON-COMPLIANT"
        if major_count >= 3:
            return "NON-COMPLIANT"
        if major_count > 0:
            return "PARTIALLY COMPLIANT"
        return "COMPLIANT"
