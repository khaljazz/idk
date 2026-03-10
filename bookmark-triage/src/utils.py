"""
URL parsing and small helper functions.
"""

from urllib.parse import urlparse


def normalize_url(raw: str) -> str | None:
    """Clean up a raw URL string. Returns None if it's not usable."""
    raw = raw.strip().strip('"').strip("'")
    if not raw:
        return None

    # Skip non-http links (javascript:, mailto:, file://, etc.)
    if raw.startswith(("javascript:", "mailto:", "file:", "data:", "about:")):
        return None

    # Add scheme if missing
    if not raw.startswith(("http://", "https://")):
        raw = "https://" + raw

    try:
        parsed = urlparse(raw)
        if not parsed.netloc:
            return None
        # Rebuild a clean URL (scheme + netloc + path, drop fragments)
        clean = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if parsed.query:
            clean += f"?{parsed.query}"
        # Remove trailing slash for consistency
        clean = clean.rstrip("/")
        return clean
    except Exception:
        return None


def extract_domain(url: str) -> str:
    """Pull the domain (netloc) out of a URL."""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        # Strip www. prefix for cleaner matching
        if domain.startswith("www."):
            domain = domain[4:]
        return domain
    except Exception:
        return ""


def url_contains_build_hints(url: str, domain: str, keywords: list[str]) -> bool:
    """Quick check if the URL or domain contains any build-related keywords."""
    text = (url + " " + domain).lower()
    return any(kw in text for kw in keywords)
