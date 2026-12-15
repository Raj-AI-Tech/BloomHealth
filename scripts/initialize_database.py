"""Initialize SQLite schema and idempotently seed synthetic hospital dataset."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
for p in (str(ROOT_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.database.connection import SessionLocal
from app.database.seed import seed_database


def main() -> None:
    db = SessionLocal()
    try:
        counts = seed_database(db)
        print("BloomHealth database initialized successfully:", counts)
    finally:
        db.close()


if __name__ == "__main__":
    main()
