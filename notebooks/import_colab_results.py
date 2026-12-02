"""Merge the results zip from colab_guards.ipynb into the local caches.

    python notebooks/import_colab_results.py path/to/evenhand-colab-results.zip

Afterwards, `evenhand run` on the Colab configs reads every finished model's
answers from the cache and writes the reports without loading any model.
Results are keyed by a hash of the model settings and the text, so rows from
one dataset are harmless in the other's cache.
"""

from __future__ import annotations

import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHES = [ROOT / "examples" / name / ".evenhand-cache" / "results.sqlite" for name in ("hatecheck", "aya")]


def merge(source: Path, target: Path) -> int:
    target.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(target))
    try:
        db.execute("CREATE TABLE IF NOT EXISTS results (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        before = db.execute("SELECT COUNT(*) FROM results").fetchone()[0]
        db.execute("ATTACH DATABASE ? AS colab", (str(source),))
        db.execute("INSERT OR IGNORE INTO results SELECT key, value FROM colab.results")
        db.commit()
        return db.execute("SELECT COUNT(*) FROM results").fetchone()[0] - before
    finally:
        db.close()


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(argv[1]) as bundle:
        bundle.extract("results.sqlite", tmp)
        source = Path(tmp) / "results.sqlite"
        for cache in CACHES:
            print(f"{cache.relative_to(ROOT)}: {merge(source, cache):,} results added")
        for name in ("done.json", "run-info.json"):
            if name in bundle.namelist():
                print(f"\n{name}:\n{bundle.read(name).decode()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
