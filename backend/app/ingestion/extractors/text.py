import csv
import io
import re
import zipfile
from typing import NamedTuple

import pymupdf
from docx import Document as Docx


class Block(NamedTuple):
    text: str
    page: int | None = None
    section: str | None = None


class ExtractionError(Exception):
    pass


def _pdf(data: bytes) -> list[Block]:
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        return [Block(p.get_text(), page=i) for i, p in enumerate(pdf, 1)]


def _docx(data: bytes) -> list[Block]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if sum(i.file_size for i in archive.infolist()) > 200_000_000:
            raise ExtractionError("file expands to too much data")
    doc = Docx(io.BytesIO(data))
    blocks, section, lines = [], None, []
    for p in doc.paragraphs:
        if p.style.name.startswith("Heading"):
            blocks.append(Block("\n\n".join(lines), section=section))
            section, lines = p.text, []
        lines.append(p.text)
    blocks.append(Block("\n\n".join(lines), section=section))
    for table in doc.tables:
        rows = [" | ".join(c.text for c in r.cells) for r in table.rows]
        blocks.append(Block("\n\n".join(rows), section="Table"))
    return blocks


def _markdown(text: str) -> list[Block]:
    blocks, section, lines, fenced = [], None, [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        heading = None if fenced else re.match(r"#{1,6}\s+(.*)", line)
        if heading:
            blocks.append(Block("\n".join(lines), section=section))
            section, lines = heading.group(1), []
        lines.append(line)
    blocks.append(Block("\n".join(lines), section=section))
    return blocks


def _csv(text: str) -> list[Block]:
    rows = csv.DictReader(io.StringIO(text))
    lines = ["; ".join(f"{k}: {v}" for k, v in row.items()) for row in rows]
    return [Block("\n\n".join(lines))]


def extract(data: bytes, file_type: str) -> list[Block]:
    try:
        if file_type == "pdf":
            blocks = _pdf(data)
        elif file_type == "docx":
            blocks = _docx(data)
        else:
            text = data.decode("utf-8-sig")
            if file_type == "md":
                blocks = _markdown(text)
            elif file_type == "csv":
                blocks = _csv(text)
            else:
                blocks = [Block(text)]
    except ExtractionError:
        raise
    except Exception as exc:
        raise ExtractionError("could not read this file") from exc
    blocks = [b._replace(text=b.text.replace("\x00", "").strip()) for b in blocks]
    blocks = [b for b in blocks if b.text]
    if not blocks:
        raise ExtractionError("no text found (scanned files aren't supported yet)")
    return blocks