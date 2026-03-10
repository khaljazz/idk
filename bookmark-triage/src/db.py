"""
SQLite database setup and query helpers.
All database access goes through this module.
"""

import sqlite3
import json
from models import DB_PATH, CREATE_TABLE_SQL


def get_connection() -> sqlite3.Connection:
    """Open (or create) the SQLite database and return a connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # access columns by name
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db():
    """Create the bookmarks table if it doesn't exist yet."""
    conn = get_connection()
    conn.execute(CREATE_TABLE_SQL)
    conn.commit()
    conn.close()
    print(f"[db] Database ready at {DB_PATH}")


# ---------------------------------------------------------------------------
# Insert / update helpers
# ---------------------------------------------------------------------------

def insert_bookmark(conn: sqlite3.Connection, url: str, domain: str,
                    source_type: str = "unknown") -> bool:
    """Insert a single bookmark. Returns True if inserted, False if duplicate."""
    try:
        conn.execute(
            "INSERT INTO bookmarks (url, domain, source_type) VALUES (?, ?, ?)",
            (url, domain, source_type),
        )
        return True
    except sqlite3.IntegrityError:
        # Duplicate URL — already in the database
        return False


def update_bucket(conn: sqlite3.Connection, bookmark_id: int,
                  site_bucket: str, status: str):
    """Set the site_bucket and status for a bookmark."""
    conn.execute(
        """UPDATE bookmarks
           SET site_bucket = ?, status = ?, updated_at = datetime('now')
           WHERE id = ?""",
        (site_bucket, status, bookmark_id),
    )


def update_classification(conn: sqlite3.Connection, bookmark_id: int,
                          data: dict, status: str):
    """Store Ollama classification results for a bookmark."""
    conn.execute(
        """UPDATE bookmarks SET
            is_build_related = ?,
            short_summary = ?,
            tags_json = ?,
            main_category = ?,
            sub_category = ?,
            usefulness_score = ?,
            build_score = ?,
            notes = ?,
            status = ?,
            updated_at = datetime('now')
           WHERE id = ?""",
        (
            1 if data.get("is_build_related") else 0,
            data.get("short_summary", ""),
            json.dumps(data.get("tags", [])),
            data.get("main_category", ""),
            data.get("sub_category", ""),
            data.get("usefulness_score", 0),
            data.get("build_score", 0),
            data.get("notes", ""),
            status,
            bookmark_id,
        ),
    )


def mark_error(conn: sqlite3.Connection, bookmark_id: int, note: str):
    """Mark a bookmark as errored with a note."""
    conn.execute(
        """UPDATE bookmarks SET status = 'error', notes = ?,
           updated_at = datetime('now') WHERE id = ?""",
        (note, bookmark_id),
    )


# ---------------------------------------------------------------------------
# Query helpers
# ---------------------------------------------------------------------------

def get_all_by_status(conn: sqlite3.Connection, status: str) -> list[sqlite3.Row]:
    """Return all bookmarks with the given status."""
    return conn.execute(
        "SELECT * FROM bookmarks WHERE status = ?", (status,)
    ).fetchall()


def get_all_by_bucket(conn: sqlite3.Connection, bucket: str) -> list[sqlite3.Row]:
    """Return all bookmarks in a given site bucket."""
    return conn.execute(
        "SELECT * FROM bookmarks WHERE site_bucket = ?", (bucket,)
    ).fetchall()


def get_build_related_ranked(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return all build-related bookmarks sorted by scores descending."""
    return conn.execute(
        """SELECT * FROM bookmarks
           WHERE is_build_related = 1
           ORDER BY build_score DESC, usefulness_score DESC"""
    ).fetchall()


def get_x_non_build(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return X/Twitter bookmarks that are NOT build-related."""
    return conn.execute(
        """SELECT * FROM bookmarks
           WHERE site_bucket = 'x'
             AND (is_build_related = 0 OR is_build_related IS NULL)"""
    ).fetchall()


def get_non_priority_buckets(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Return bookmarks from non-priority buckets (web, other, docs without build)."""
    return conn.execute(
        """SELECT * FROM bookmarks
           WHERE site_bucket NOT IN ('x', 'instagram', 'youtube')
             AND (is_build_related = 0 OR is_build_related IS NULL)
           ORDER BY site_bucket, domain"""
    ).fetchall()


def count_by_status(conn: sqlite3.Connection) -> dict:
    """Return a dict of status → count."""
    rows = conn.execute(
        "SELECT status, COUNT(*) as cnt FROM bookmarks GROUP BY status"
    ).fetchall()
    return {r["status"]: r["cnt"] for r in rows}


def count_by_bucket(conn: sqlite3.Connection) -> dict:
    """Return a dict of site_bucket → count."""
    rows = conn.execute(
        "SELECT site_bucket, COUNT(*) as cnt FROM bookmarks GROUP BY site_bucket"
    ).fetchall()
    return {r["site_bucket"]: r["cnt"] for r in rows}


def total_count(conn: sqlite3.Connection) -> int:
    """Total number of bookmarks in the database."""
    row = conn.execute("SELECT COUNT(*) as cnt FROM bookmarks").fetchone()
    return row["cnt"]
