"""
Bookmark Triage Tool — CLI entry point.

Usage:
    python main.py              Run the full pipeline (import → bucket → classify → export)
    python main.py import       Import bookmarks only
    python main.py bucket       Bucket bookmarks only
    python main.py classify     Classify queued bookmarks with Ollama
    python main.py export       Export CSVs only
    python main.py status       Show database status counts
"""

import sys
import os

# Make sure we can import sibling modules when running from src/
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db import get_connection, init_db, count_by_status, count_by_bucket, total_count
from importer import run_import
from bucketer import run_bucketing
from classifier import run_classification
from exporter import run_export
from models import DATA_DIR, INPUT_DIR, EXPORT_DIR


def show_status():
    """Print a summary of what's in the database."""
    init_db()
    conn = get_connection()

    total = total_count(conn)
    if total == 0:
        print("[status] Database is empty. Run 'import' first.")
        conn.close()
        return

    print(f"\n[status] Total bookmarks: {total}")

    print("\n  By status:")
    for status, cnt in sorted(count_by_status(conn).items()):
        print(f"    {status:15s}: {cnt}")

    print("\n  By bucket:")
    for bucket, cnt in sorted(count_by_bucket(conn).items()):
        label = bucket if bucket else "(none)"
        print(f"    {label:15s}: {cnt}")

    conn.close()
    print()


def run_full_pipeline():
    """Run all steps in order."""
    print("=" * 60)
    print("  BOOKMARK TRIAGE — Full Pipeline")
    print("=" * 60)

    # Ensure directories exist
    os.makedirs(INPUT_DIR, exist_ok=True)
    os.makedirs(EXPORT_DIR, exist_ok=True)

    print("\n--- Step 1: Import ---")
    run_import()

    print("\n--- Step 2: Bucket ---")
    run_bucketing()

    print("\n--- Step 3: Classify (Ollama) ---")
    run_classification()

    print("\n--- Step 4: Export ---")
    run_export()

    print("\n--- Status ---")
    show_status()

    print("=" * 60)
    print("  Done! Check data/exports/ for your CSV files.")
    print("=" * 60)


def main():
    args = sys.argv[1:]

    if not args:
        run_full_pipeline()
        return

    command = args[0].lower()

    if command == "import":
        run_import()
    elif command == "bucket":
        run_bucketing()
    elif command == "classify":
        run_classification()
    elif command == "export":
        run_export()
    elif command == "status":
        show_status()
    else:
        print(f"Unknown command: {command}")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
