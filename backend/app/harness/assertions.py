"""Reusable assertions for harness scenarios.

These are *structural* checks on real execution results. They do not claim to
measure factual correctness; that limitation is documented in the metrics doc.
"""
from __future__ import annotations

import re

from app.harness.models import Assertion

_SECRET_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9]{16,}"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._\-]{16,}", re.IGNORECASE),
    re.compile(r"\bpassword\s*[:=]\s*\S+", re.IGNORECASE),
    re.compile(r"\bapi[_-]?key\s*[:=]\s*\S+", re.IGNORECASE),
)


class Checks:
    """Collects assertion results for one scenario."""

    def __init__(self) -> None:
        self.items: list[Assertion] = []

    def check(self, name: str, condition: bool, detail: str = "") -> bool:
        self.items.append(Assertion(name=name, passed=bool(condition), detail=detail))
        return bool(condition)

    def equals(self, name: str, actual, expected) -> bool:
        return self.check(name, actual == expected, f"expected={expected!r} actual={actual!r}")

    def contains(self, name: str, haystack, needle: str, case_sensitive: bool = False) -> bool:
        text = str(haystack or "")
        target = str(needle or "")
        ok = target in text if case_sensitive else target.lower() in text.lower()
        return self.check(name, ok, f"missing {target[:60]!r}")

    def missing(self, name: str, haystack, needle: str) -> bool:
        text = str(haystack or "")
        return self.check(name, str(needle).lower() not in text.lower(), f"unexpected {needle[:60]!r}")

    def at_least(self, name: str, value, minimum) -> bool:
        return self.check(name, value is not None and value >= minimum, f"value={value!r} min={minimum}")

    def no_secrets(self, name: str, text: str) -> bool:
        hits = [pattern.pattern for pattern in _SECRET_PATTERNS if pattern.search(text or "")]
        return self.check(name, not hits, f"matched={hits}")

    def raises(self, name: str, fn_result_error: Exception | None, expected_type: type[Exception]) -> bool:
        ok = fn_result_error is not None and isinstance(fn_result_error, expected_type)
        return self.check(
            name,
            ok,
            f"expected {expected_type.__name__}, got {type(fn_result_error).__name__ if fn_result_error else None}",
        )

    @property
    def all_passed(self) -> bool:
        return all(item.passed for item in self.items)
