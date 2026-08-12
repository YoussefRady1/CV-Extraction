"""The decision layer.

Final score = 50% semantic similarity + 50% skill coverage.

Similarity alone rewards a CV that "sounds like" the role.
Coverage alone rewards keyword stuffing.
Together they disagree loudly when something is off, which is the useful part.
"""

from functools import lru_cache

import numpy as np
from sentence_transformers import SentenceTransformer

from . import skills
from .jobs import JOBS
from .preprocess import chunk, clean

MODEL_NAME = "all-MiniLM-L6-v2"
THRESHOLD = 0.45
SIM_WEIGHT = 0.5


@lru_cache(maxsize=1)
def get_encoder(name: str = MODEL_NAME) -> SentenceTransformer:
    """Downloads ~80 MB the first time, then loads from local cache."""
    return SentenceTransformer(name)


def embed_document(text: str, encoder) -> np.ndarray:
    """Encode a long CV by averaging its chunk vectors."""
    vectors = encoder.encode(chunk(text), normalize_embeddings=True)
    mean = np.asarray(vectors).mean(axis=0)
    norm = np.linalg.norm(mean)
    return mean / norm if norm else mean


@lru_cache(maxsize=1)
def job_vectors() -> dict[str, np.ndarray]:
    encoder = get_encoder()
    return {
        title: embed_document(
            spec["description"] + " " + " ".join(spec["core"] + spec["nice"]), encoder
        )
        for title, spec in JOBS.items()
    }


def score_one(raw_text: str, title: str, cv_vector: np.ndarray | None = None) -> dict:
    encoder = get_encoder()
    cleaned = clean(raw_text)
    vector = cv_vector if cv_vector is not None else embed_document(cleaned, encoder)

    similarity = float(np.dot(vector, job_vectors()[title]))
    similarity = max(0.0, min(1.0, (similarity + 0.15) / 0.85))  # spread a useful range

    cov = skills.coverage(cleaned, JOBS[title])
    final = SIM_WEIGHT * similarity + (1 - SIM_WEIGHT) * cov["score"]

    return {
        "title": title,
        "score": final,
        "similarity": similarity,
        "coverage": cov["score"],
        "matched": cov["core_hit"] + cov["nice_hit"],
        "missing": cov["core_missing"],
        "verdict": "Match" if final >= THRESHOLD else "No match",
    }


def rank_all(raw_text: str) -> list[dict]:
    """Score the CV against every role, best first."""
    encoder = get_encoder()
    vector = embed_document(clean(raw_text), encoder)
    results = [score_one(raw_text, title, vector) for title in JOBS]
    return sorted(results, key=lambda r: r["score"], reverse=True)
