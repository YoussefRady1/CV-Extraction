"""Score a whole folder of CVs and write a CSV.

    python scripts/batch_score.py data/cvs "DevOps Engineer"
    python scripts/batch_score.py data/cvs            # best role per CV
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from src.matcher import rank_all, score_one
from src.parser import read_folder


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(1)

    folder = sys.argv[1]
    title = sys.argv[2] if len(sys.argv) > 2 else None

    cvs = read_folder(folder)
    print(f"read {len(cvs)} CVs")

    rows = []
    for cv in cvs:
        result = score_one(cv["text"], title) if title else rank_all(cv["text"])[0]
        rows.append({
            "file": cv["file"],
            "best_role": result["title"],
            "score": round(result["score"], 3),
            "similarity": round(result["similarity"], 3),
            "coverage": round(result["coverage"], 3),
            "verdict": result["verdict"],
            "matched_skills": ", ".join(result["matched"][:12]),
        })

    out = Path("data/results.csv")
    pd.DataFrame(rows).sort_values("score", ascending=False).to_csv(out, index=False)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
