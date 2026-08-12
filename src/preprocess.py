"""Light text cleaning. Deliberately gentle — 'c++', 'node.js' and 'ci/cd'
must survive, so we only strip contact noise and collapse whitespace."""

import re

EMAIL = re.compile(r"\S+@\S+")
URL = re.compile(r"https?://\S+|www\.\S+")
PHONE = re.compile(r"\+?\d[\d\s\-()]{7,}\d")
KEEP = re.compile(r"[^a-z0-9+#./&\- ]")


def clean(text: str) -> str:
    text = text.lower()
    text = EMAIL.sub(" ", text)
    text = URL.sub(" ", text)
    text = PHONE.sub(" ", text)
    text = KEEP.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def chunk(text: str, size: int = 180, overlap: int = 30) -> list[str]:
    """MiniLM truncates long input, so split into overlapping word windows
    and let the caller average the vectors."""
    words = text.split()
    if len(words) <= size:
        return [text] if words else [""]
    step = size - overlap
    return [" ".join(words[i:i + size]) for i in range(0, len(words), step)]
