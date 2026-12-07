"""Scenario modules.

Importing this package registers every scenario in the global registry. The
order below is the execution order used by ``--suite all``.
"""
from __future__ import annotations

from app.harness.scenarios import routing  # noqa: F401
from app.harness.scenarios import skills  # noqa: F401
from app.harness.scenarios import tools  # noqa: F401
from app.harness.scenarios import memory  # noqa: F401
from app.harness.scenarios import security  # noqa: F401
from app.harness.scenarios import output  # noqa: F401
from app.harness.scenarios import regression  # noqa: F401

__all__ = ["routing", "skills", "tools", "memory", "security", "output", "regression"]
