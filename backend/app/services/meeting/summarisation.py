import re
import uuid
from dataclasses import dataclass, field
from enum import Enum

from app.core.config import get_settings


class MeetingType(str, Enum):
    DRUGS_CONSULTATIVE = "drugs_consultative"
    TECHNICAL_ADVISORY = "technical_advisory"
    SAE_REVIEW = "sae_review"
    REGULAR_REVIEW = "regular_review"


@dataclass
class ActionItem:
    description: str
    assignee: str | None = None
    deadline: str | None = None
    priority: str = "MEDIUM"


@dataclass
class DecisionItem:
    description: str
    context: str | None = None
    decided_by: str | None = None


@dataclass
class MeetingSummary:
    id: uuid.UUID
    meeting_type: MeetingType
    title: str
    date: str
    participants: list[str] = field(default_factory=list)
    key_decisions: list[DecisionItem] = field(default_factory=list)
    action_items: list[ActionItem] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)
    standardised_summary: str = ""
    raw_transcript: str = ""


class MeetingSummarisationService:
    def __init__(self):
        self._settings = get_settings()
        self._whisper_model = None

    def _ensure_whisper(self):
        if self._whisper_model is not None:
            return
        import whisper
        self._whisper_model = whisper.load_model("medium")

    def transcribe_audio(self, audio_path: str, language: str = "en") -> str:
        self._ensure_whisper()
        result = self._whisper_model.transcribe(audio_path, language=language, fp16=True)
        return result["text"]

    def transcribe_audio_multilingual(self, audio_path: str) -> dict:
        self._ensure_whisper()
        result = self._whisper_model.transcribe(audio_path, fp16=True)
        return {
            "text": result["text"],
            "language": result.get("language", "unknown"),
            "segments": [
                {
                    "start": seg["start"],
                    "end": seg["end"],
                    "text": seg["text"],
                }
                for seg in result.get("segments", [])
            ],
        }

    def summarise_meeting(self, transcript: str, meeting_type: MeetingType = MeetingType.REGULAR_REVIEW, metadata: dict | None = None) -> MeetingSummary:
        metadata = metadata or {}
        participants = self._extract_participants(transcript)
        decisions = self._extract_decisions(transcript)
        action_items = self._extract_action_items(transcript)
        next_steps = self._extract_next_steps(transcript)
        standardised = self._generate_standardised_format(
            transcript, participants, decisions, action_items, next_steps, meeting_type
        )

        return MeetingSummary(
            id=uuid.uuid4(),
            meeting_type=meeting_type,
            title=metadata.get("title", "Meeting Summary"),
            date=metadata.get("date", "Unknown"),
            participants=participants,
            key_decisions=decisions,
            action_items=action_items,
            next_steps=next_steps,
            standardised_summary=standardised,
            raw_transcript=transcript,
        )

    def _extract_participants(self, text: str) -> list[str]:
        speaker_pattern = re.compile(r"(?:Speaker\s*\d+|[\w]+(?:\s[\w]+)*?)(?::|–|—)\s*", re.IGNORECASE)
        speakers = set()
        for match in speaker_pattern.finditer(text):
            speaker = match.group().rstrip(":–— ").strip()
            if speaker and len(speaker) < 50:
                speakers.add(speaker)
        return sorted(speakers) if speakers else ["Unknown"]

    def _extract_decisions(self, text: str) -> list[DecisionItem]:
        decisions = []
        decision_patterns = [
            r"(?:it was (?:decided|agreed|resolved) that)\s*(.+?)(?:\n|$)",
            r"(?:decision[:\s]+)\s*(.+?)(?:\n|$)",
            r"(?:approved[:\s]+)\s*(.+?)(?:\n|$)",
            r"(?:the committee (?:decided|agreed|approved))\s*(.+?)(?:\n|$)",
        ]
        for pattern in decision_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE | re.DOTALL):
                decision_text = match.group(1).strip()
                if decision_text and len(decision_text) > 10:
                    decisions.append(DecisionItem(description=decision_text))
        return decisions

    def _extract_action_items(self, text: str) -> list[ActionItem]:
        items = []
        action_patterns = [
            r"(?:action\s*item[:\s]*)\s*(.+?)(?:\n|$)",
            r"(?:to-?do[:\s]*)\s*(.+?)(?:\n|$)",
            r"(?:follow[\s-]?up[:\s]*)\s*(.+?)(?:\n|$)",
            r"(?:shall|will|must|should)\s+(.+?)(?:\n|$)",
        ]
        for pattern in action_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE | re.DOTALL):
                action_text = match.group(1).strip()
                if action_text and len(action_text) > 10:
                    assignee = self._find_assignee(action_text)
                    items.append(ActionItem(
                        description=action_text,
                        assignee=assignee,
                        priority="MEDIUM",
                    ))
        return items

    def _extract_next_steps(self, text: str) -> list[str]:
        steps = []
        next_step_patterns = [
            r"(?:next\s+step[:\s]*)\s*(.+?)(?:\n|$)",
            r"(?:going\s+forward[:\s]*)\s*(.+?)(?:\n|$)",
        ]
        for pattern in next_step_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE | re.DOTALL):
                step = match.group(1).strip()
                if step and len(step) > 5:
                    steps.append(step)
        return steps

    def _find_assignee(self, text: str) -> str | None:
        assignee_pattern = re.compile(r"(?:by|assigned\s+to|responsible)\s+([\w\s]+?)(?:\.|,|;|\n|$)", re.IGNORECASE)
        match = assignee_pattern.search(text)
        return match.group(1).strip() if match else None

    def _generate_standardised_format(
        self,
        transcript: str,
        participants: list[str],
        decisions: list[DecisionItem],
        action_items: list[ActionItem],
        next_steps: list[str],
        meeting_type: MeetingType,
    ) -> str:
        template = f"""CDSCO MEETING SUMMARY — {meeting_type.value.upper()}
{'=' * 60}

PARTICIPANTS: {', '.join(participants)}

KEY DECISIONS:
{chr(10).join(f'  {i+1}. {d.description}' for i, d in enumerate(decisions)) or '  None recorded'}

ACTION ITEMS:
{chr(10).join(f'  {i+1}. {a.description}' + (f' [Assignee: {a.assignee}]' if a.assignee else '') + f' [Priority: {a.priority}]' for i, a in enumerate(action_items)) or '  None recorded'}

NEXT STEPS:
{chr(10).join(f'  {i+1}. {s}' for i, s in enumerate(next_steps)) or '  None recorded'}

SUMMARY:
{transcript[:500]}{'...' if len(transcript) > 500 else ''}
"""
        return template
