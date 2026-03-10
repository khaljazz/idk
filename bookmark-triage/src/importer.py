"""
Import bookmarks from text or CSV files into the database.

Supported formats:
  - .txt  → one URL per line
  - .csv  → looks for a column named 'url', 'URL', 'href', or 'link'
            falls back to the first column if none found
"""

import csv
import os
from db import get_connection, insert_bookmark, init_db
from utils import normalize_url, extract_domain
from models import INPUT_DIR


def _find_input_files() -> list[str]:
    """Return paths to all .txt and .csv files in data/input/."""
    files = []
    for name in sorted(os.listdir(INPUT_DIR)):
        if name.lower().endswith((".txt", ".csv")):
            files.append(os.path.join(INPUT_DIR, name))
    return files


def _read_txt(path: str) -> list[str]:
    """Read a plain text file, one URL per line."""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return [line.strip() for line in f if line.strip()]


def _read_csv(path: str) -> list[str]:
    """Read a CSV and pull URLs from the best-matching column."""
    urls = []
    with open(path, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            return urls

        # Find the URL column
        url_col = None
        for col in reader.fieldnames:
            if col.strip().lower() in ("url", "href", "link"):
                url_col = col
                break
        if url_col is None:
            url_col = reader.fieldnames[0]  # fallback to first column

        for row in reader:
            val = row.get(url_col, "").strip()
            if val:
                urls.append(val)
    return urls


def run_import():
    """Main import entry point. Reads all input files and inserts into DB."""
    init_db()
    files = _find_input_files()

    if not files:
        print(f"[import] No .txt or .csv files found in {INPUT_DIR}")
        print(f"[import] Place your bookmarks file(s) there and re-run.")
        return

    conn = get_connection()
    total_raw = 0
    total_inserted = 0
    total_skipped = 0
    total_invalid = 0

    for fpath in files:
        fname = os.path.basename(fpath)
        print(f"[import] Reading {fname}...")

        if fpath.lower().endswith(".csv"):
            raw_urls = _read_csv(fpath)
            source = "csv"
        else:
            raw_urls = _read_txt(fpath)
            source = "txt"

        file_inserted = 0
        file_skipped = 0
        file_invalid = 0

        for raw in raw_urls:
            total_raw += 1
            url = normalize_url(raw)
            if url is None:
                file_invalid += 1
                continue
            domain = extract_domain(url)
            inserted = insert_bookmark(conn, url, domain, source_type=source)
            if inserted:
                file_inserted += 1
            else:
                file_skipped += 1

        conn.commit()
        print(f"  → {len(raw_urls)} lines | {file_inserted} new | "
              f"{file_skipped} duplicates | {file_invalid} invalid")

        total_inserted += file_inserted
        total_skipped += file_skipped
        total_invalid += file_invalid

    conn.close()
    print(f"\n[import] Done. {total_inserted} inserted, "
          f"{total_skipped} duplicates skipped, {total_invalid} invalid URLs.")
