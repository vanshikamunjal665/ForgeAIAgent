"""Stage 0: document ingestion, provenance-safe copies and paragraph-aware chunks."""

from __future__ import annotations

import csv
import itertools
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from .config import Settings, get_settings
from .schemas import Chunk, DocumentInfo
from .utils import clip, safe_id, sha256_file, write_json

SUPPORTED_EXTENSIONS = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".csv": "csv",
    ".txt": "txt",
    ".md": "md",
}
MAX_CHUNKS = 400
MAX_CSV_ROWS = 200

_SECTION_HEADING = re.compile(r"^section\s+\S+", re.IGNORECASE)
_NUMBERED_HEADING = re.compile(r"^\d+\.(?:\s+\S.*)?$")
_CAPS_HEADING = re.compile(r"^[A-Z][A-Z0-9 ,.&/:'()\-]{2,119}$")


@dataclass
class IngestionResult:
    documents: list[DocumentInfo] = field(default_factory=list)
    chunks: list[Chunk] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)
    copied_files: dict[str, Path] = field(default_factory=dict)  # doc_id -> copied source


def _heading(line: str) -> str:
    """Return a cleaned section heading when *line* looks like one, else ''."""
    text = line.strip()
    if not text or len(text) > 120:
        return ""
    if text.startswith("#"):
        return text.lstrip("#").strip()
    if _SECTION_HEADING.match(text) or _NUMBERED_HEADING.match(text):
        return text
    if _CAPS_HEADING.match(text) and sum(char.isalpha() for char in text) >= 3:
        return text
    return ""


def _paragraph_units(text: str) -> list[tuple[str, str]]:
    """Split text into (paragraph, current section) units, keeping heading lines."""
    units: list[tuple[str, str]] = []
    section = ""
    buffer: list[str] = []

    def flush() -> None:
        nonlocal buffer
        paragraph = "\n".join(buffer).strip()
        if paragraph:
            units.append((paragraph, section))
        buffer = []

    for line in text.split("\n"):
        stripped = line.strip()
        heading = _heading(stripped)
        if heading:
            flush()
            section = heading
            buffer.append(stripped)
        elif not stripped:
            flush()
        else:
            buffer.append(stripped)
    flush()
    return units


def _tail(text: str, overlap: int) -> str:
    """Last *overlap* characters, starting on a word boundary where possible."""
    if overlap <= 0 or not text:
        return ""
    tail = text[-overlap:]
    space = tail.find(" ")
    return (tail[space + 1:] if 0 <= space < len(tail) - 1 else tail).strip()


def _split_at_word(text: str, limit: int) -> tuple[str, str]:
    """Split at the last space within *limit*; hard-split only for overlong words."""
    if len(text) <= limit:
        return text, ""
    cut = text.rfind(" ", 0, limit + 1)
    if cut <= 0:
        cut = limit
    head = text[:cut].rstrip()
    rest = text[cut:].lstrip() if cut == limit else text[cut + 1:].lstrip()
    return head, rest


def _chunk_text(text: str, chunk_chars: int, overlap: int) -> list[tuple[str, str]]:
    """Pack paragraphs into (text, section) chunks with a bounded character overlap."""
    limit = max(1, chunk_chars)
    carry = max(0, min(overlap, limit // 2))
    units = _paragraph_units(text)
    chunks: list[tuple[str, str]] = []
    current = ""
    section = ""

    def flush() -> None:
        nonlocal current, section
        if current.strip():
            chunks.append((current.strip(), section))
        current, section = "", ""

    for unit, unit_section in units:
        if not current:
            current, section = unit, unit_section
        elif len(current) + 2 + len(unit) <= limit:
            current += "\n\n" + unit
        else:
            prefix = _tail(current, carry)
            flush()
            current = (prefix + "\n\n" + unit) if prefix else unit
            section = unit_section
        while len(current) > limit:
            head, rest = _split_at_word(current, limit)
            chunks.append((head.strip(), section))
            prefix = _tail(head, carry)
            if len(prefix) >= len(head):
                # A word longer than the chunk cannot yield a shorter overlap; move on.
                prefix = ""
            current = ((prefix + " " + rest) if prefix else rest).strip()

    flush()
    return chunks


class Ingestion:
    """Extract supported files into traceable documents and bounded chunks."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def ingest(self, paths: list[Path], work_dir: Path) -> IngestionResult:
        work = Path(work_dir)
        documents_dir = work / "documents"
        documents_dir.mkdir(parents=True, exist_ok=True)

        documents: list[DocumentInfo] = []
        chunks: list[Chunk] = []
        copied_files: dict[str, Path] = {}
        skipped: list[str] = []
        notes: list[str] = []
        used_ids: set[str] = set()
        seen_paths: set[Path] = set()
        total_chars = 0
        truncated = False

        for raw_path in paths:
            source = Path(raw_path)
            extension = source.suffix.lower()
            if extension not in SUPPORTED_EXTENSIONS:
                skipped.append(f"{source.name}: unsupported extension '{source.suffix or '(none)'}'")
                continue
            if not source.is_file():
                skipped.append(f"{source.name}: source file not found")
                continue
            resolved = source.resolve()
            if resolved in seen_paths:
                skipped.append(f"{source.name}: duplicate input path ignored")
                continue
            seen_paths.add(resolved)

            try:
                text, note = self._extract(source, extension)
            except Exception as exc:  # noqa: BLE001 - one bad file must not abort the run
                skipped.append(f"{source.name}: could not read ({clip(str(exc), 120)})")
                continue

            try:
                digest = sha256_file(source)
                copied = self._copy_source(source, documents_dir)
            except OSError as exc:
                skipped.append(f"{source.name}: could not copy ({clip(str(exc), 120)})")
                continue

            base_id = f"{safe_id(source.stem, 36)}_{digest[:8]}"
            doc_id = base_id
            suffix_index = 2
            while doc_id in used_ids:
                doc_id = f"{base_id}_{suffix_index}"
                suffix_index += 1
            used_ids.add(doc_id)

            document = DocumentInfo(
                doc_id=doc_id,
                filename=source.name,
                kind=SUPPORTED_EXTENSIONS[extension],
                chars=len(text),
                sha256=digest,
                note=note,
            )
            documents.append(document)
            copied_files[doc_id] = copied
            total_chars += len(text)

            if not text.strip():
                skipped.append(f"{source.name}: no extractable text; recorded with 0 chars")
                continue
            if note:
                notes.append(f"{source.name}: {note}")

            room = MAX_CHUNKS - len(chunks)
            if room <= 0:
                truncated = True
                continue
            doc_chunks = _chunk_text(
                text, self.settings.forgeai_chunk_chars, self.settings.forgeai_chunk_overlap
            )
            if len(doc_chunks) > room:
                truncated = True
                notes.append(f"{source.name}: kept {room} of {len(doc_chunks)} chunks")
            for index, (chunk_text, section) in enumerate(doc_chunks[:room]):
                chunks.append(
                    Chunk(
                        doc_id=doc_id,
                        chunk_id=f"{doc_id}#c{index:03d}",
                        text=chunk_text,
                        section=section,
                        index=index,
                    )
                )
            document.chunk_count = min(len(doc_chunks), room)

        stats: dict[str, Any] = {
            "usable_document_count": sum(1 for doc in documents if doc.chars > 0),
            "chunk_count": len(chunks),
            "skipped": skipped,
            "total_chars": total_chars,
            "notes": notes,
            "truncated_chunks": truncated,
        }
        if truncated:
            skipped.append(f"chunk cap of {MAX_CHUNKS} reached; remaining chunks omitted")

        document_payload = [doc.model_dump(mode="json") for doc in documents]
        chunk_payload = [chunk.model_dump(mode="json") for chunk in chunks]
        write_json(work / "documents.json", document_payload)
        write_json(work / "chunks.json", chunk_payload)
        # The chat runner reads these artifacts from extraction/ for a completed run.
        write_json(work / "extraction" / "documents.json", document_payload)
        write_json(work / "extraction" / "chunks.json", chunk_payload)

        return IngestionResult(
            documents=documents,
            chunks=chunks,
            stats=stats,
            copied_files=copied_files,
        )

    @staticmethod
    def _extract(path: Path, extension: str) -> tuple[str, str]:
        """Return (text, note); a note records extraction limits or empty content."""
        if extension == ".pdf":
            return Ingestion._extract_pdf(path)
        if extension == ".docx":
            return Ingestion._extract_docx(path)
        if extension == ".csv":
            return Ingestion._extract_csv(path)
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        return text.replace("\r\n", "\n").replace("\r", "\n").strip(), ""

    @staticmethod
    def _extract_pdf(path: Path) -> tuple[str, str]:
        with path.open("rb") as handle:
            reader = PdfReader(handle)
            pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n\n".join(pages).strip()
        note = "" if text else "no extractable text (scanned or empty PDF)"
        return text, note

    @staticmethod
    def _extract_docx(path: Path) -> tuple[str, str]:
        from docx import Document

        document = Document(str(path))
        lines = [paragraph.text.strip() for paragraph in document.paragraphs]
        lines = [line for line in lines if line]
        for table in document.tables:
            if lines:
                lines.append("")
            for row in table.rows:
                cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
                lines.append(" | ".join(cells))
        return "\n".join(lines).strip(), ""

    @staticmethod
    def _extract_csv(path: Path) -> tuple[str, str]:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.reader(handle)
            rows = list(itertools.islice(reader, MAX_CSV_ROWS + 2))
        if not rows:
            return "", "empty CSV file"
        header = [clip(cell.strip(), 120) for cell in rows[0]]
        lines = ["Columns: " + (", ".join(header) if any(header) else "(none)")]
        data_rows = rows[1:]
        for number, row in enumerate(data_rows[:MAX_CSV_ROWS], start=1):
            values = []
            for position, cell in enumerate(row):
                label = header[position] if position < len(header) and header[position] else f"col_{position + 1}"
                values.append(f"{label}={clip(cell.strip(), 200)}")
            lines.append(f"Row {number}: " + ", ".join(values))
        note = f"CSV limited to the first {MAX_CSV_ROWS} data rows" if len(data_rows) > MAX_CSV_ROWS else ""
        return "\n".join(lines), note

    @staticmethod
    def _copy_source(source: Path, documents_dir: Path) -> Path:
        """Copy a source under documents/ using a safe, collision-free filename."""
        stem = Path(source.name).stem
        extension = Path(source.name).suffix
        safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._")[:80] or "document"
        target = documents_dir / f"{safe_stem}{extension}"
        counter = 2
        while target.exists() and target.resolve() != source.resolve():
            target = documents_dir / f"{safe_stem}_{counter}{extension}"
            counter += 1
        if target.resolve() != source.resolve():
            shutil.copy2(source, target)
        return target
