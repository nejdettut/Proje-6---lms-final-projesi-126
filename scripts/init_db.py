"""Initialize the SQLite database tables."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database import check_db_connection, init_db  # noqa: E402


def main() -> None:
    """Create all tables and verify connectivity."""
    init_db()
    ok = check_db_connection()
    if not ok:
        raise RuntimeError("Database connection verification failed.")
    print("Database initialized successfully and connection verified.")


if __name__ == "__main__":
    main()
