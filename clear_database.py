"""Clear all rows from the SQLite database without touching the schema."""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

TABLES_TO_CLEAR = [
    "votes",
    "voters",
    "candidates",
    "admin_faces",
    "audit_log",
]
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "voting.db"
FACES_DIR = BASE_DIR / "data" / "faces"
CANDIDATES_DIR = BASE_DIR / "data" / "candidates"


def table_count(conn: sqlite3.Connection, table: str) -> int:
    row = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()
    return int(row[0]) if row else 0


def remove_files(directory: Path) -> int:
    if not directory.exists():
        return 0

    deleted = 0
    for item in directory.iterdir():
        if item.is_file():
            item.unlink()
            deleted += 1
    return deleted


def clear_database(keep_settings: bool, force: bool, delete_images: bool) -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        tables = list(TABLES_TO_CLEAR)
        if not keep_settings:
            tables.append("settings")

        counts = {table: table_count(conn, table) for table in tables}

        print(f"Database: {DB_PATH}")
        print("About to remove data from:")
        for table in tables:
            print(f"  - {table}: {counts[table]} row(s)")
        if delete_images:
            print(f"  - face images in {FACES_DIR}")
            print(f"  - candidate images in {CANDIDATES_DIR}")

        if not force:
            confirm = input("Type YES to continue: ").strip()
            if confirm != "YES":
                print("Cancelled. No changes made.")
                return

        for table in tables:
            conn.execute(f"DELETE FROM {table}")

        placeholders = ",".join("?" for _ in TABLES_TO_CLEAR)
        conn.execute(
            f"DELETE FROM sqlite_sequence WHERE name IN ({placeholders})",
            tuple(TABLES_TO_CLEAR),
        )
        if not keep_settings:
            conn.execute("DELETE FROM sqlite_sequence WHERE name = ?", ("settings",))

        conn.commit()

        print("Remaining rows after cleanup:")
        for table in tables:
            print(f"  - {table}: {table_count(conn, table)} row(s)")

    if delete_images:
        deleted_faces = remove_files(FACES_DIR)
        deleted_candidates = remove_files(CANDIDATES_DIR)
        print("Deleted image files:")
        print(f"  - faces: {deleted_faces}")
        print(f"  - candidates: {deleted_candidates}")

    print("Database rows removed successfully. Schema was preserved.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Erase all database rows while keeping the SQLite schema intact."
    )
    parser.add_argument(
        "--keep-settings",
        action="store_true",
        help="Preserve rows in the settings table.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Skip the YES confirmation prompt.",
    )
    parser.add_argument(
        "--delete-images",
        action="store_true",
        help="Also delete files inside data/faces and data/candidates.",
    )
    args = parser.parse_args()
    clear_database(
        keep_settings=args.keep_settings,
        force=args.force,
        delete_images=args.delete_images,
    )


if __name__ == "__main__":
    main()
