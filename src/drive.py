"""Download CVs from Google Drive share links.

Handles the link formats people actually paste:
    https://drive.google.com/open?id=FILE_ID
    https://drive.google.com/file/d/FILE_ID/view?usp=sharing
    https://drive.google.com/uc?id=FILE_ID
    https://docs.google.com/document/d/FILE_ID/edit      (native Google Doc)

Files are cached by ID, so re-running does not re-download.
"""

import re
from pathlib import Path

import requests

ID_PATTERNS = [
    re.compile(r"/file/d/([a-zA-Z0-9_-]{20,})"),
    re.compile(r"/document/d/([a-zA-Z0-9_-]{20,})"),
    re.compile(r"[?&]id=([a-zA-Z0-9_-]{20,})"),
]

DIRECT = "https://drive.google.com/uc?export=download&id={id}"
DOC_EXPORT = "https://docs.google.com/document/d/{id}/export?format=pdf"

MAGIC = {b"%PDF": ".pdf", b"PK\x03\x04": ".docx"}


def extract_id(link: str) -> str | None:
    """Pull the Drive file ID out of any of the usual link shapes."""
    link = str(link).strip()
    for pattern in ID_PATTERNS:
        found = pattern.search(link)
        if found:
            return found.group(1)
    return None


def is_google_doc(link: str) -> bool:
    return "docs.google.com/document" in str(link)


def _confirm_token(response: requests.Response) -> str | None:
    """Large files show an interstitial page instead of the bytes."""
    for key, value in response.cookies.items():
        if key.startswith("download_warning"):
            return value
    if b"confirm=" in response.content[:20000]:
        found = re.search(rb"confirm=([0-9A-Za-z_-]+)", response.content[:20000])
        if found:
            return found.group(1).decode()
    return None


def download(link: str, folder: str | Path, timeout: int = 60) -> Path:
    """Download one CV. Returns the local path. Raises on failure."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)

    file_id = extract_id(link)
    if not file_id:
        raise ValueError("No Google Drive file ID found in that link")

    cached = list(folder.glob(f"{file_id}.*"))
    if cached:
        return cached[0]

    session = requests.Session()
    url = DOC_EXPORT.format(id=file_id) if is_google_doc(link) else DIRECT.format(id=file_id)

    response = session.get(url, timeout=timeout)
    token = _confirm_token(response)
    if token:
        response = session.get(f"{url}&confirm={token}", timeout=timeout)

    head = response.content[:4]
    suffix = next((ext for magic, ext in MAGIC.items() if head.startswith(magic)), None)

    if suffix is None:
        if b"<html" in response.content[:2000].lower():
            raise PermissionError(
                "Drive returned a web page, not a file — the link is probably "
                "restricted. It needs 'Anyone with the link can view'."
            )
        raise ValueError("Downloaded file is neither a PDF nor a DOCX")

    path = folder / f"{file_id}{suffix}"
    path.write_bytes(response.content)
    return path
