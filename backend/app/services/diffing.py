import difflib
import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Document, DocumentChunk, DocumentDiff
from app.schemas.diff import ChangedSection, DiffResponse


class DiffService:
    def __init__(self, db: AsyncSession):
        self._db = db

    async def compute_diff(self, doc_v1_id: uuid.UUID, doc_v2_id: uuid.UUID) -> DiffResponse:
        v1_chunks = await self._get_chunks(doc_v1_id)
        v2_chunks = await self._get_chunks(doc_v2_id)

        v1_sections = self._align_by_section(v1_chunks)
        v2_sections = self._align_by_section(v2_chunks)

        changed_sections: list[ChangedSection] = []
        critical = False

        all_section_keys = set(v1_sections.keys()) | set(v2_sections.keys())
        for section in all_section_keys:
            v1_text = v1_sections.get(section, "")
            v2_text = v2_sections.get(section, "")

            if v1_text == v2_text:
                continue

            change_type = self._classify_change(v1_text, v2_text)
            significance = self._assess_significance(section, change_type)
            if significance == "HIGH":
                critical = True

            changed_sections.append(ChangedSection(
                section=section,
                change_type=change_type,
                significance=significance,
            ))

        summary = await self._generate_summary(changed_sections)

        diff_record = DocumentDiff(
            doc_v1_id=doc_v1_id,
            doc_v2_id=doc_v2_id,
            diff_summary=summary,
            changed_sections=[cs.model_dump() for cs in changed_sections],
            critical_changes=critical,
        )
        self._db.add(diff_record)
        await self._db.flush()

        diff_html = self._generate_html_diff(v1_sections, v2_sections)

        return DiffResponse(
            changed_sections=changed_sections,
            critical_changes=critical,
            summary=summary,
            diff_html=diff_html,
        )

    async def _get_chunks(self, doc_id: uuid.UUID) -> list[DocumentChunk]:
        result = await self._db.execute(
            select(DocumentChunk).where(DocumentChunk.document_id == doc_id).order_by(DocumentChunk.chunk_index)
        )
        return list(result.scalars().all())

    def _align_by_section(self, chunks: list[DocumentChunk]) -> dict[str, str]:
        sections: dict[str, str] = {}
        for chunk in chunks:
            key = chunk.section_title or f"section_{chunk.chunk_index}"
            sections[key] = sections.get(key, "") + "\n" + chunk.content
        return sections

    def _classify_change(self, v1: str, v2: str) -> str:
        if not v1:
            return "ADDED"
        if not v2:
            return "REMOVED"
        ratio = difflib.SequenceMatcher(None, v1, v2).ratio()
        if ratio > 0.9:
            return "MINOR_EDIT"
        if ratio > 0.5:
            return "SUBSTANTIVE"
        return "MAJOR_REVISION"

    def _assess_significance(self, section: str, change_type: str) -> str:
        high_risk_keywords = {"safety", "adverse", "contraindication", "warning", "risk", "dosage"}
        section_lower = section.lower()
        if any(kw in section_lower for kw in high_risk_keywords) and change_type in ("SUBSTANTIVE", "MAJOR_REVISION"):
            return "HIGH"
        if change_type in ("SUBSTANTIVE", "MAJOR_REVISION"):
            return "MEDIUM"
        return "LOW"

    async def _generate_summary(self, changes: list[ChangedSection]) -> str:
        if not changes:
            return "No changes detected between versions."
        parts = [f"{cs.section}: {cs.change_type} ({cs.significance})" for cs in changes]
        return "Detected changes — " + "; ".join(parts)

    def _generate_html_diff(self, v1_sections: dict[str, str], v2_sections: dict[str, str]) -> str:
        html_parts = []
        all_keys = set(v1_sections.keys()) | set(v2_sections.keys())
        for key in sorted(all_keys):
            v1 = v1_sections.get(key, "")
            v2 = v2_sections.get(key, "")
            if v1 == v2:
                continue
            diff = difflib.HtmlDiff().make_table(
                v1.splitlines(), v2.splitlines(),
                fromdesc=f"v1: {key}", todesc=f"v2: {key}"
            )
            html_parts.append(diff)
        return "\n".join(html_parts)
