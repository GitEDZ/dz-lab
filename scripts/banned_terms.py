"""Fail if any banned term appears in the repo.

The banned list is stored only as SHA-256 hashes (scripts/banned_terms.sha256),
so this public repo never contains the words it is guarding against.
Every 1-, 2- and 3-word sequence in every tracked text file is hashed and checked.

    uv run python scripts/banned_terms.py            # scan, exit 1 on any hit
    uv run python scripts/banned_terms.py --add "x"  # add a term (stores its hash)
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HASHES = ROOT / "scripts" / "banned_terms.sha256"
WORD = re.compile(r"[a-z0-9]+")
SKIP_SUFFIXES = {".parquet", ".duckdb", ".png", ".jpg", ".lock"}


def digest(term: str) -> str:
    return hashlib.sha256(" ".join(WORD.findall(term.lower())).encode()).hexdigest()


def load() -> set[str]:
    if not HASHES.exists():
        return set()
    return {ln.split()[0] for ln in HASHES.read_text().splitlines() if ln.strip()}


def tracked_files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [ROOT / p for p in out.splitlines() if Path(p).suffix not in SKIP_SUFFIXES]


def scan() -> int:
    banned, hits = load(), []
    for path in tracked_files():
        if path == HASHES or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            words = WORD.findall(line.lower())
            for n in (1, 2, 3):
                for i in range(len(words) - n + 1):
                    if digest(" ".join(words[i : i + n])) in banned:
                        hits.append(f"{path.relative_to(ROOT)}:{lineno}")
    for h in sorted(set(hits)):
        print(f"BANNED TERM: {h}")
    print(f"banned-terms scan: {len(banned)} terms, {len(set(hits))} hits")
    return 1 if hits else 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--add", action="append", default=[])
    args = ap.parse_args()
    if args.add:
        current = load() | {digest(t) for t in args.add}
        HASHES.write_text("\n".join(sorted(current)) + "\n")
        print(f"{len(current)} hashed terms stored")
        return
    sys.exit(scan())


if __name__ == "__main__":
    main()
