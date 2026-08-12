"""Keyword extraction.

Two layers, on purpose:
  1. dictionary match  — exact, explainable, what you show the recruiter
  2. KeyBERT phrases   — catches wording you never listed (optional)
"""

import re

from .jobs import all_skills

# Some skills are written many ways in real CVs.
ALIASES: dict[str, list[str]] = {
    "ci/cd": ["ci cd", "cicd", "continuous integration", "continuous delivery"],
    "node.js": ["nodejs", "node js"],
    "next.js": ["nextjs", "next js"],
    "machine learning": ["ml"],
    "deep learning": ["dl"],
    "nlp": ["natural language processing"],
    "scikit-learn": ["sklearn", "scikit learn"],
    "power bi": ["powerbi"],
    "ui/ux": ["ui ux", "uiux", "user experience", "user interface"],
    "postgresql": ["postgres"],
    "github actions": ["gh actions"],
    "google analytics": ["ga4"],
    "aws": ["amazon web services"],
    "gcp": ["google cloud"],
}


def _patterns(term: str) -> list[str]:
    return [term] + ALIASES.get(term, [])


def _found(text: str, term: str) -> bool:
    """Whole-word match so 'r' does not fire inside 'react'."""
    for variant in _patterns(term):
        escaped = re.escape(variant)
        if re.search(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])", text):
            return True
    return False


def extract(text: str, vocabulary: list[str] | None = None) -> set[str]:
    """Return every known skill present in the cleaned CV text."""
    vocabulary = vocabulary or all_skills()
    return {term for term in vocabulary if _found(text, term)}


def coverage(text: str, spec: dict) -> dict:
    """How much of one role's skill list this CV covers."""
    core_hit = {s for s in spec["core"] if _found(text, s)}
    nice_hit = {s for s in spec["nice"] if _found(text, s)}

    core_ratio = len(core_hit) / max(len(spec["core"]), 1)
    nice_ratio = len(nice_hit) / max(len(spec["nice"]), 1)

    return {
        "core_hit": sorted(core_hit),
        "core_missing": sorted(set(spec["core"]) - core_hit),
        "nice_hit": sorted(nice_hit),
        # core skills carry most of the weight
        "score": 0.75 * core_ratio + 0.25 * nice_ratio,
    }


def key_phrases(raw_text: str, encoder, top_n: int = 12) -> list[tuple[str, float]]:
    """Optional extra layer. Returns [] if KeyBERT is not installed."""
    try:
        from keybert import KeyBERT
    except ImportError:
        return []
    model = KeyBERT(model=encoder)
    return model.extract_keywords(
        raw_text,
        keyphrase_ngram_range=(1, 2),
        stop_words="english",
        use_mmr=True,
        diversity=0.6,
        top_n=top_n,
    )
