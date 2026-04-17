import re
import uuid
from dataclasses import dataclass

from app.core.config import get_settings


@dataclass(frozen=True)
class Chunk:
    chunk_id: uuid.UUID
    content: str
    chunk_index: int
    page_no: int | None
    section_title: str | None
    token_count: int
    has_table: bool
    has_figure: bool


class ChunkingService:
    def __init__(self):
        self._settings = get_settings()
        self._target_tokens = self._settings.CHUNK_TARGET_TOKENS
        self._overlap_tokens = self._settings.CHUNK_OVERLAP_TOKENS

    def chunk_document(self, text: str, page_map: dict[int, str] | None = None) -> list[Chunk]:
        sections = self._split_by_sections(text)
        all_chunks: list[Chunk] = []
        chunk_index = 0

        for section_title, section_text in sections:
            paragraphs = self._split_by_paragraphs(section_text)
            current_chunk_parts: list[str] = []
            current_token_count = 0
            page_no = self._infer_page(section_title, page_map)
            has_table = self._contains_table(section_text)
            has_figure = self._contains_figure(section_text)

            for para in paragraphs:
                para_tokens = self._estimate_tokens(para)
                if current_token_count + para_tokens > self._target_tokens and current_chunk_parts:
                    all_chunks.append(self._build_chunk(
                        current_chunk_parts, chunk_index, page_no, section_title, has_table, has_figure
                    ))
                    chunk_index += 1
                    overlap_text = " ".join(current_chunk_parts[-1:]) if current_chunk_parts else ""
                    current_chunk_parts = [overlap_text] if overlap_text else []
                    current_token_count = self._estimate_tokens(overlap_text) if overlap_text else 0

                current_chunk_parts.append(para)
                current_token_count += para_tokens

            if current_chunk_parts:
                all_chunks.append(self._build_chunk(
                    current_chunk_parts, chunk_index, page_no, section_title, has_table, has_figure
                ))
                chunk_index += 1

        return all_chunks

    def _split_by_sections(self, text: str) -> list[tuple[str | None, str]]:
        heading_pattern = re.compile(
            r"^(?:#{1,6}\s+|\d+(?:\.\d+)*\s+[A-Z]|CHAPTER|SECTION|PART)\s+.+",
            re.MULTILINE,
        )
        sections: list[tuple[str | None, str]] = []
        last_end = 0
        last_title = None

        for match in heading_pattern.finditer(text):
            if match.start() > last_end:
                sections.append((last_title, text[last_end:match.start()]))
            last_title = match.group().strip()
            last_end = match.end()

        if last_end < len(text):
            sections.append((last_title, text[last_end:]))

        if not sections:
            sections.append((None, text))

        return sections

    def _split_by_paragraphs(self, text: str) -> list[str]:
        paragraphs = re.split(r"\n\s*\n", text)
        return [p.strip() for p in paragraphs if p.strip()]

    def _estimate_tokens(self, text: str) -> int:
        return len(text.split())

    def _contains_table(self, text: str) -> bool:
        return bool(re.search(r"(\|.*\|.*\|)|(\t.*\t)|(\+\-+\+)", text))

    def _contains_figure(self, text: str) -> bool:
        return bool(re.search(r"(Figure|Fig\.?|Diagram)\s*\d", text, re.IGNORECASE))

    def _infer_page(self, section_title: str | None, page_map: dict[int, str] | None) -> int | None:
        if page_map is None or section_title is None:
            return None
        for page, title in page_map.items():
            if section_title.lower() in title.lower():
                return page
        return None

    def _build_chunk(
        self,
        parts: list[str],
        index: int,
        page_no: int | None,
        section_title: str | None,
        has_table: bool,
        has_figure: bool,
    ) -> Chunk:
        content = " ".join(parts)
        return Chunk(
            chunk_id=uuid.uuid4(),
            content=content,
            chunk_index=index,
            page_no=page_no,
            section_title=section_title,
            token_count=self._estimate_tokens(content),
            has_table=has_table,
            has_figure=has_figure,
        )
