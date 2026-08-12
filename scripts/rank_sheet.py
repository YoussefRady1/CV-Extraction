"""Rank a whole spreadsheet of candidates.

    python scripts/rank_sheet.py candidates.xlsx "AI Engineer"

Writes data/ranked.xlsx sorted best-first.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.jobs import JOBS
from src.sheet import run_batch


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__)
        print("Roles:", ", ".join(JOBS))
        raise SystemExit(1)

    sheet_path, role = sys.argv[1], sys.argv[2]
    if role not in JOBS:
        print(f"Unknown role '{role}'. Available: {', '.join(JOBS)}")
        raise SystemExit(1)

    def progress(done, total):
        print(f"\rdownloading {done}/{total}", end="", flush=True)

    table = run_batch(sheet_path, role, on_progress=progress)
    print()

    out = Path("data/ranked.xlsx")
    out.parent.mkdir(exist_ok=True)
    table.to_excel(out, index=False)

    scored = table[table.score.notna()]
    print(f"scored {len(scored)}/{len(table)} candidates")
    print(f"matches: {(scored.verdict == 'Match').sum()}")
    print(f"\nwrote {out}\n")
    print(table[["name", "score", "verdict"]].head(15).to_string(index=False))


if __name__ == "__main__":
    main()
