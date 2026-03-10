"""
Assign each imported bookmark to a site bucket based on its domain.
"""

from db import get_connection, get_all_by_status, update_bucket
from models import (
    STATUS_IMPORTED, STATUS_BUCKETED, STATUS_QUEUED, STATUS_SIDE_BUCKET,
    BUCKET_RULES, BUCKET_WEB, BUILD_CANDIDATE_BUCKETS, BUILD_HINT_KEYWORDS,
)
from utils import url_contains_build_hints


def _match_bucket(domain: str) -> str:
    """Determine the site bucket for a domain using BUCKET_RULES."""
    domain_lower = domain.lower()
    for domains_list, bucket_name in BUCKET_RULES:
        for pattern in domains_list:
            # Match exact domain or subdomain (e.g. "api.github.com" matches "github.com")
            if domain_lower == pattern or domain_lower.endswith("." + pattern):
                return bucket_name
    # Check if domain contains "docs" or "doc" as a fallback for docs bucket
    if "docs." in domain_lower or "doc." in domain_lower:
        return "docs"
    return BUCKET_WEB


def run_bucketing():
    """Assign buckets to all bookmarks that have status='imported'."""
    conn = get_connection()
    rows = get_all_by_status(conn, STATUS_IMPORTED)

    if not rows:
        print("[bucket] No imported bookmarks to bucket.")
        conn.close()
        return

    print(f"[bucket] Bucketing {len(rows)} bookmarks...")

    counts = {}
    queued = 0
    side = 0

    for row in rows:
        domain = row["domain"] or ""
        url = row["url"] or ""
        bucket = _match_bucket(domain)

        counts[bucket] = counts.get(bucket, 0) + 1

        # Decide status: if this bucket is a build candidate AND the URL
        # has build-related hints, mark it as 'queued' for Ollama.
        # Otherwise mark as 'side_bucket' (still stored, just not deeply analyzed).
        if bucket in BUILD_CANDIDATE_BUCKETS:
            if url_contains_build_hints(url, domain, BUILD_HINT_KEYWORDS):
                update_bucket(conn, row["id"], bucket, STATUS_QUEUED)
                queued += 1
            else:
                update_bucket(conn, row["id"], bucket, STATUS_SIDE_BUCKET)
                side += 1
        else:
            # Social / media buckets — side bucket by default
            update_bucket(conn, row["id"], bucket, STATUS_SIDE_BUCKET)
            side += 1

    conn.commit()
    conn.close()

    print("[bucket] Bucket counts:")
    for b, c in sorted(counts.items()):
        print(f"  {b:12s}: {c}")
    print(f"[bucket] {queued} queued for Ollama, {side} in side buckets.")
