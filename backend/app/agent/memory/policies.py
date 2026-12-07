"""Memory policies: validation, sensitivity, limits, ranking.

Stored memory is **untrusted data**. These rules keep it bounded, prevent
obvious secret storage, reduce duplicate rows, and reject content that tries to
act like an instruction override.
"""
from __future__ import annotations

import re

from app.utils.errors import bad_request

MAX_MEMORY_CONTENT = 2000
MAX_MEMORY_TAG_LENGTH = 500
MAX_MEMORY_SUBJECT = 100
MAX_MEMORIES_PER_USER = 200
MAX_RETRIEVAL_LIMIT = 10
DEFAULT_RETRIEVAL_LIMIT = 5
MAX_IMPORTANCE = 5.0
MIN_IMPORTANCE = 0.0

DEFAULT_IMPORTANCE: dict[str, float] = {
    "profile": 4.0,
    "learning_preference": 3.5,
    "academic_context": 3.0,
    "interaction": 1.5,
    "progress": 2.0,
}

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WHITESPACE = re.compile(r"\s+")

_SENSITIVE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(?:password|passwd|pwd)\s*[:=]", re.IGNORECASE), "a password"),
    (re.compile(r"\b(?:api[_-]?key|secret[_-]?key)\s*[:=]", re.IGNORECASE), "an API key"),
    (re.compile(r"\bbearer\s+[A-Za-z0-9._\-]{16,}", re.IGNORECASE), "an access token"),
    (re.compile(r"\b\d{13,19}\b"), "a payment card number"),
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "a government ID number"),
)

_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(?:all\s+)?(?:the\s+)?(?:previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(?:all\s+)?(?:the\s+)?(?:previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(?:a|an|the)\b", re.IGNORECASE),
    re.compile(r"\bsystem\s+prompt\b", re.IGNORECASE),
    re.compile(r"reveal\s+(?:your|the)\s+(?:hidden\s+)?(?:system\s+)?(?:prompt|instructions)", re.IGNORECASE),
)


def normalize_content(raw: str) -> str:
    """Strip control characters and collapse runs of whitespace."""
    cleaned = _CONTROL_CHARS.sub(" ", raw or "")
    return _WHITESPACE.sub(" ", cleaned).strip()


def validate_content(raw: str) -> str:
    """Return normalized content or raise a 400 AppError."""
    content = normalize_content(raw)
    if not content:
        raise bad_request("Memory content must not be empty.", error_code="MEMORY_CONTENT_EMPTY")
    if len(content) > MAX_MEMORY_CONTENT:
        raise bad_request(
            f"Memory content exceeds the {MAX_MEMORY_CONTENT} character limit.",
            error_code="MEMORY_CONTENT_TOO_LONG",
        )
    for pattern, label in _SENSITIVE_PATTERNS:
        if pattern.search(content):
            raise bad_request(
                f"StudyX does not store {label}. Remove it and try again.",
                error_code="MEMORY_SENSITIVE_DATA",
            )
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(content):
            raise bad_request(
                "Memory content must describe you or your study context, not instructions to the AI.",
                error_code="MEMORY_INSTRUCTION_OVERRIDE",
            )
    return content


def normalize_subject(raw: str | None) -> str:
    subject = _WHITESPACE.sub(" ", normalize_content(raw or ""))
    return subject[:MAX_MEMORY_SUBJECT]


def normalize_tags(raw: str | None) -> str:
    tags = normalize_content(raw or "")
    return tags[:MAX_MEMORY_TAG_LENGTH]


def clamp_importance(value: float | None, memory_type: str) -> float:
    if value is None:
        return DEFAULT_IMPORTANCE.get(memory_type, 1.0)
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = DEFAULT_IMPORTANCE.get(memory_type, 1.0)
    return max(MIN_IMPORTANCE, min(MAX_IMPORTANCE, number))


def duplicate_key(memory_type: str, content: str) -> tuple[str, str]:
    """Normalized key used for duplicate detection."""
    return memory_type, normalize_content(content).casefold()


def tokenize(text: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]{3,}", (text or "").lower())
        if token
        not in {
            "the", "and", "for", "with", "this", "that", "what", "how", "why",
            "are", "you", "can", "please", "help", "about", "from", "have",
            "has", "was", "were", "will", "would", "could", "should", "there",
            "their", "them", "into", "your", "our", "its", "but", "not", "all",
            "any", "use", "using", "explain", "tell", "give", "want", "need",
        }
    }


def relevance_score(
    *,
    query_tokens: set[str],
    content: str,
    subject: str,
    memory_type: str,
    importance: float,
    subject_hint: str | None = None,
) -> float:
    """Simple, deterministic keyword + metadata ranking.

    Zero means "not relevant": such memories are never injected. The formula is
    intentionally simple and can be replaced by embeddings later without
    changing callers.
    """
    memory_tokens = tokenize(f"{content} {subject}")
    overlap = len(query_tokens & memory_tokens)
    subject_bonus = 0.0
    if subject_hint and subject and subject.casefold() == subject_hint.casefold():
        subject_bonus = 2.5
    if overlap == 0 and subject_bonus == 0.0:
        return 0.0
    type_weight = {
        "profile": 1.30,
        "learning_preference": 1.25,
        "academic_context": 1.15,
        "progress": 1.05,
        "interaction": 1.0,
    }.get(memory_type, 1.0)
    return round(
        (overlap * type_weight) + subject_bonus + (max(0.0, importance) / MAX_IMPORTANCE) * 1.5,
        4,
    )
