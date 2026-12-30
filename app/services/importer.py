"""
Member 1 service module: dict/JSON validation, duplicate hashing, JSON/TXT export.
Build out full import/preview/export functions here on branch `member1`.
"""
import hashlib


def make_content_hash(question_text: str, options: dict) -> str:
    """Canonical SHA-256 fingerprint for duplicate detection (see docs/RULEBOOK.md Section 4)."""
    norm = lambda s: " ".join(str(s).lower().split())
    raw = norm(question_text) + "|" + "|".join(sorted(norm(v) for v in options.values()))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
