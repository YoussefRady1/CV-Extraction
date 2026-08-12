"""Read a candidate spreadsheet and run the whole batch.

Column names are detected, not hard-coded — 'CV  ', 'cv link', 'Resume URL'
and 'Full Name' vs 'Name' all work without editing anything.
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from . import drive
from .matcher import score_one
from .parser import read_path

NAME_HINTS = ["full name", "name", "candidate", "applicant", "student"]
LINK_HINTS = ["cv", "resume", "link", "url", "drive", "file"]
EXTRA_HINTS = ["university", "college", "school", "track", "major", "email"]


def _pick(columns: list[str], hints: list[str], skip: set[str] = frozenset()) -> str | None:
    lowered = {c: str(c).strip().lower() for c in columns if c not in skip}
    for hint in hints:
        for original, low in lowered.items():
            if low == hint:
                return original
    for hint in hints:
        for original, low in lowered.items():
            if hint in low:
                return original
    return None


def load_sheet(path: str | Path, sheet=0) -> tuple[pd.DataFrame, dict]:
    """Return the rows plus which columns were identified."""
    path = Path(path)
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path)
    else:
        df = pd.read_excel(path, sheet_name=sheet)

    df.columns = [str(c) for c in df.columns]
    link_col = _pick(list(df.columns), LINK_HINTS)
    name_col = _pick(list(df.columns), NAME_HINTS, skip={link_col} if link_col else set())

    if link_col is None:
        raise ValueError(
            f"No CV link column found. Columns present: {list(df.columns)}"
        )

    extras = [c for c in df.columns if c not in {link_col, name_col}
              and any(h in c.lower() for h in EXTRA_HINTS)]

    return df, {"link": link_col, "name": name_col, "extras": extras}


def fetch_all(links: list[str], folder: str | Path, workers: int = 4,
              on_progress=None) -> list[dict]:
    """Download every CV. One failure never stops the batch."""
    folder = Path(folder)
    results: list[dict] = [None] * len(links)  # type: ignore[list-item]

    def job(pair):
        index, link = pair
        try:
            return index, {"path": drive.download(link, folder), "error": None}
        except Exception as exc:  # noqa: BLE001
            return index, {"path": None, "error": str(exc)}

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for done, (index, outcome) in enumerate(pool.map(job, enumerate(links)), 1):
            results[index] = outcome
            if on_progress:
                on_progress(done, len(links))

    return results


def run_batch(sheet_path: str | Path, role: str, folder: str | Path = "data/cvs",
              on_progress=None) -> pd.DataFrame:
    """Spreadsheet in, ranked table out."""
    df, cols = load_sheet(sheet_path)
    links = df[cols["link"]].astype(str).tolist()

    downloads = fetch_all(links, folder, on_progress=on_progress)

    rows = []
    for position, (_, record) in enumerate(df.iterrows()):
        entry = {
            "name": record[cols["name"]] if cols["name"] else f"Row {position + 2}",
            "link": links[position],
        }
        for extra in cols["extras"]:
            entry[extra] = record[extra]

        got = downloads[position]
        if got["error"]:
            entry.update(score=None, verdict="Download failed", note=got["error"])
            rows.append(entry)
            continue

        try:
            text = read_path(got["path"])
            result = score_one(text, role)
            entry.update(
                score=round(result["score"] * 100, 1),
                similarity=round(result["similarity"] * 100, 1),
                coverage=round(result["coverage"] * 100, 1),
                verdict=result["verdict"],
                matched_skills=", ".join(result["matched"]),
                missing_core=", ".join(result["missing"]),
                note="",
            )
        except Exception as exc:  # noqa: BLE001
            entry.update(score=None, verdict="Unreadable", note=str(exc))

        rows.append(entry)

    out = pd.DataFrame(rows)
    return out.sort_values("score", ascending=False, na_position="last").reset_index(drop=True)
