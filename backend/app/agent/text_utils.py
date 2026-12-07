"""Pure text utilities shared by skills and tools (no project-layer imports)."""
from __future__ import annotations

import json
import re
from typing import Any

MOCK_BANNER = (
    "> **Fallback mode — no real AI model was used.** The configured provider is "
    "the deterministic MockProvider, so StudyX produced the content below with a "
    "local extractor instead of an LLM. Treat it as a mechanical aid, not as "
    "AI-authored academic advice."
)

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9'-]*")
_STOPWORDS = {
    "the", "and", "for", "with", "this", "that", "what", "how", "why", "are",
    "you", "can", "please", "help", "about", "from", "have", "has", "was",
    "were", "will", "would", "could", "should", "there", "their", "them",
    "into", "your", "our", "its", "but", "not", "all", "any", "use", "using",
    "which", "when", "where", "also", "more", "most", "some", "such", "than",
    "then", "they", "these", "those", "been", "being", "does", "did", "each",
    "other", "only", "very", "just", "like", "over", "under", "between",
}


def keywords(text: str, limit: int = 8) -> list[str]:
    """Return the most frequent meaningful words, deterministically ordered."""
    counts: dict[str, int] = {}
    for word in _WORD_RE.findall((text or "").lower()):
        if len(word) < 4 or word in _STOPWORDS:
            continue
        counts[word] = counts.get(word, 0) + 1
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    return [word for word, _ in ranked[: max(0, limit)]]


def sentences(text: str, *, min_length: int = 20) -> list[str]:
    """Split source text into clean, non-trivial fragments."""
    fragments = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    out: list[str] = []
    for fragment in fragments:
        cleaned = " ".join(fragment.split()).strip(" -#*>•\t")
        if len(cleaned) >= min_length and any(ch.isalpha() for ch in cleaned):
            out.append(cleaned)
    return out


def detect_difficulty(text: str, *, default: str = "medium") -> str:
    lowered = (text or "").lower()
    if any(word in lowered for word in ("easy", "beginner", "simple")):
        return "easy"
    if any(word in lowered for word in ("hard", "difficult", "advanced", "challenging")):
        return "hard"
    return default


def detect_count(
    text: str,
    *,
    default: int = 5,
    minimum: int = 1,
    maximum: int = 20,
) -> int:
    match = re.search(
        r"(\d+)\s*(?:flashcards?|cards?|questions?|mcqs?|items?)",
        text or "",
        re.IGNORECASE,
    )
    value = int(match.group(1)) if match else default
    return max(minimum, min(maximum, value))


def parse_json_payload(text: str) -> Any | None:
    """Best-effort extraction of a JSON value from an LLM reply."""
    if not isinstance(text, str) or not text.strip():
        return None
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = re.sub(r"^```[A-Za-z0-9_-]*\s*", "", candidate)
        candidate = re.sub(r"\s*```$", "", candidate)
    try:
        return json.loads(candidate)
    except (ValueError, TypeError):
        pass

    starts = [idx for idx in (candidate.find("["), candidate.find("{")) if idx != -1]
    if not starts:
        return None
    start = min(starts)
    closer = "]" if candidate[start] == "[" else "}"
    end = candidate.rfind(closer)
    if end <= start:
        return None
    try:
        return json.loads(candidate[start : end + 1])
    except (ValueError, TypeError):
        return None


def one_line(text: str, limit: int = 120) -> str:
    collapsed = " ".join((text or "").split())
    return collapsed if len(collapsed) <= limit else collapsed[: limit - 1] + "…"


def strip_command_prefix(message: str, pattern: str) -> str:
    """Remove a leading command phrase from a natural-language request."""
    cleaned = re.sub(pattern, "", message, count=1, flags=re.IGNORECASE).strip(" :\n\t")
    return cleaned or message.strip()
