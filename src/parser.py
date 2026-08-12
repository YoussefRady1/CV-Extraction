"""Turn a CV file into raw text. Handles .pdf, .docx and .txt."""

from pathlib import Path
import io

import fitz  # PyMuPDF
import docx


def read_pdf(data: bytes) -> str:
    with fitz.open(stream=data, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def read_docx(data: bytes) -> str:
    document = docx.Document(io.BytesIO(data))
    parts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            parts.extend(cell.text for cell in row.cells)
    return "\n".join(parts)


def read_bytes(data: bytes, filename: str) -> str:
    """Main entry point — used by the Streamlit uploader."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        text = read_pdf(data)
    elif suffix == ".docx":
        text = read_docx(data)
    elif suffix in {".txt", ".md"}:
        text = data.decode("utf-8", errors="ignore")
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    if len(text.strip()) < 50:
        raise ValueError(
            "Almost no text found. This CV is probably a scanned image — "
            "it would need OCR (pytesseract) to read."
        )
    return text


def read_path(path: str | Path) -> str:
    path = Path(path)
    return read_bytes(path.read_bytes(), path.name)


def read_folder(folder: str | Path) -> list[dict]:
    """Read every CV in a folder. Bad files are skipped, not fatal."""
    results = []
    for path in sorted(Path(folder).rglob("*")):
        if path.suffix.lower() not in {".pdf", ".docx", ".txt", ".md"}:
            continue
        try:
            results.append({"file": path.name, "text": read_path(path)})
        except Exception as exc:  # noqa: BLE001
            print(f"skipped {path.name}: {exc}")
    return results
