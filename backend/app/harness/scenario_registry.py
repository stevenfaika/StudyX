"""Scenario registry — decorator-based, deterministic ordering, duplicate-safe."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Awaitable, Callable

from app.harness.models import Category, ScenarioResult

ScenarioFn = Callable[["HarnessContext"], Awaitable[ScenarioResult]]


@dataclass(frozen=True)
class RegisteredScenario:
    id: str
    name: str
    category: str
    description: str
    expected: str
    tags: tuple[str, ...] = field(default_factory=tuple)
    func: ScenarioFn | None = None


class DuplicateScenarioError(ValueError):
    pass


class ScenarioRegistry:
    def __init__(self) -> None:
        self._items: dict[str, RegisteredScenario] = {}
        self._order: list[str] = []

    def register(self, scenario: RegisteredScenario) -> None:
        if scenario.id in self._items:
            raise DuplicateScenarioError(f"Scenario '{scenario.id}' is already registered.")
        if scenario.category not in {c.value for c in Category}:
            raise ValueError(f"Unknown category '{scenario.category}'.")
        self._items[scenario.id] = scenario
        self._order.append(scenario.id)

    def all(self) -> list[RegisteredScenario]:
        return [self._items[scenario_id] for scenario_id in self._order]

    def by_category(self, category: str) -> list[RegisteredScenario]:
        return [s for s in self.all() if s.category == category]

    def by_id(self, scenario_id: str) -> RegisteredScenario | None:
        return self._items.get(scenario_id)

    def ids(self) -> list[str]:
        return list(self._order)

    def __len__(self) -> int:
        return len(self._order)


registry = ScenarioRegistry()


def scenario(
    *,
    id: str,
    name: str,
    category: Category | str,
    description: str,
    expected: str,
    tags: tuple[str, ...] = (),
):
    """Decorator that registers an async scenario function."""
    category_value = category.value if isinstance(category, Category) else category

    def decorator(func: ScenarioFn) -> ScenarioFn:
        registry.register(
            RegisteredScenario(
                id=id,
                name=name,
                category=category_value,
                description=description,
                expected=expected,
                tags=tuple(tags),
                func=func,
            )
        )
        return func

    return decorator
