"""
Export bookmarks from the database into CSV files.
"""

import csv
import os
from db import (
    get_connection, get_build_related_ranked,
    get_all_by_bucket, get_x_non_build, get_non_priority_buckets,
)
from models import EXPORT_DIR, BUCKET_INSTAGRAM, BUCKET_YOUTUBE


# Columns to include in every export
EXPORT_COLUMNS = [
    "id", "url", "domain", "site_bucket", "status",
    "is_build_related", "short_summary", "tags_json",
    "main_category", "sub_category",
    "usefulness_score", "build_score", "notes",
]


def _write_csv(filename: str, rows: list, columns: list[str] = None):
    """Write a list of sqlite3.Row objects to a CSV file."""
    if columns is None:
        columns = EXPORT_COLUMNS

    path = os.path.join(EXPORT_DIR, filename)
    os.makedirs(EXPORT_DIR, exist_ok=True)

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(columns)
        for row in rows:
            writer.writerow([row[col] for col in columns])

    print(f"  → {filename}: {len(rows)} rows")
    return path


def run_export():
    """Export all result CSVs."""
    conn = get_connection()

    print("[export] Exporting CSV files...")

    # 1) Build-related ranked
    build_rows = get_build_related_ranked(conn)
    _write_csv("ai_build_ranked.csv", build_rows)

    # 2) Instagram bucket
    insta_rows = get_all_by_bucket(conn, BUCKET_INSTAGRAM)
    _write_csv("instagram_bucket.csv", insta_rows)

    # 3) YouTube bucket
    yt_rows = get_all_by_bucket(conn, BUCKET_YOUTUBE)
    _write_csv("youtube_bucket.csv", yt_rows)

    # 4) X / Twitter non-build
    x_rows = get_x_non_build(conn)
    _write_csv("x_non_build.csv", x_rows)

    # 5) Other buckets (web, other, docs that aren't build-related)
    other_rows = get_non_priority_buckets(conn)
    _write_csv("other_buckets.csv", other_rows)

    conn.close()
    print(f"[export] All files saved to {EXPORT_DIR}")
