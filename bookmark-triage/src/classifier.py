"""
Call local Ollama to classify build-related bookmark candidates.
Processes one bookmark at a time, parses JSON response, stores results.
"""

import json
import urllib.request
import urllib.error
from db import (
    get_connection, get_all_by_status,
    update_classification, mark_error,
)
from models import (
    STATUS_QUEUED, STATUS_PROCESSED, STATUS_ERROR,
    OLLAMA_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT,
    CLASSIFICATION_PROMPT,
)


def _call_ollama(url: str, domain: str) -> dict | None:
    """Send a single bookmark to Ollama and parse the JSON response."""
    prompt = CLASSIFICATION_PROMPT.format(url=url, domain=domain)

    payload = json.dumps({
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
    }).encode("utf-8")

    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(req, timeout=OLLAMA_TIMEOUT) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as e:
        print(f"    [ollama] Connection error: {e}")
        return None
    except TimeoutError:
        print("    [ollama] Request timed out")
        return None
    except Exception as e:
        print(f"    [ollama] Unexpected error: {e}")
        return None

    # Ollama wraps the model output in {"response": "..."}
    raw_text = body.get("response", "")

    try:
        result = json.loads(raw_text)
    except json.JSONDecodeError:
        # Try to extract JSON from the response if there's extra text
        start = raw_text.find("{")
        end = raw_text.rfind("}") + 1
        if start != -1 and end > start:
            try:
                result = json.loads(raw_text[start:end])
            except json.JSONDecodeError:
                print(f"    [ollama] Could not parse JSON from response")
                return None
        else:
            print(f"    [ollama] No JSON found in response")
            return None

    return result


def _validate_result(data: dict) -> dict:
    """Ensure all expected keys exist with sane defaults."""
    return {
        "is_build_related": bool(data.get("is_build_related", False)),
        "short_summary": str(data.get("short_summary", ""))[:500],
        "tags": data.get("tags", []) if isinstance(data.get("tags"), list) else [],
        "main_category": str(data.get("main_category", "other"))[:100],
        "sub_category": str(data.get("sub_category", ""))[:100],
        "usefulness_score": _clamp(data.get("usefulness_score", 0), 1, 10),
        "build_score": _clamp(data.get("build_score", 0), 1, 10),
        "notes": str(data.get("notes", ""))[:500],
    }


def _clamp(val, lo, hi):
    """Clamp a value to [lo, hi]. Returns lo if val is not a number."""
    try:
        return max(lo, min(hi, int(val)))
    except (TypeError, ValueError):
        return lo


def run_classification():
    """Classify all queued bookmarks via Ollama."""
    conn = get_connection()
    rows = get_all_by_status(conn, STATUS_QUEUED)

    if not rows:
        print("[classify] No queued bookmarks to classify.")
        conn.close()
        return

    print(f"[classify] {len(rows)} bookmarks queued for Ollama classification.")
    print(f"[classify] Using model: {OLLAMA_MODEL}")
    print(f"[classify] Ollama endpoint: {OLLAMA_URL}")
    print()

    success = 0
    errors = 0

    for i, row in enumerate(rows, 1):
        url = row["url"]
        domain = row["domain"] or ""
        print(f"  [{i}/{len(rows)}] {url[:80]}...", end=" ", flush=True)

        result = _call_ollama(url, domain)

        if result is None:
            mark_error(conn, row["id"], "ollama returned no valid JSON")
            errors += 1
            print("ERROR")
        else:
            clean = _validate_result(result)
            update_classification(conn, row["id"], clean, STATUS_PROCESSED)
            build = "BUILD" if clean["is_build_related"] else "skip"
            print(f"OK ({build}, score={clean['build_score']})")
            success += 1

        # Commit every 10 to avoid losing progress
        if i % 10 == 0:
            conn.commit()

    conn.commit()
    conn.close()
    print(f"\n[classify] Done. {success} classified, {errors} errors.")
