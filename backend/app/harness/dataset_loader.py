"""Dataset loading for data-driven scenarios (routing / regression).

Datasets live next to the scenarios as JSON so they can be extended without
touching code. ``load_dataset`` returns an empty list with a clear error when a
file is missing instead of fabricating cases.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_DATASET_DIR = Path(__file__).resolve().parent / "datasets"


class DatasetError(ValueError):
    pass


def dataset_path(name: str) -> Path:
    safe = name.replace("..", "").replace("/", "").replace("\\", "")
    return _DATASET_DIR / f"{safe}.json"


def load_dataset(name: str) -> list[dict[str, Any]]:
    path = dataset_path(name)
    if not path.exists():
        raise DatasetError(f"Dataset '{name}' not found at {path.name}.")
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise DatasetError(f"Dataset '{name}' must be a JSON array.")
    for index, row in enumerate(data):
        if not isinstance(row, dict) or "id" not in row:
            raise DatasetError(f"Dataset '{name}' row {index} is missing an 'id'.")
    return data


def list_datasets() -> list[str]:
    if not _DATASET_DIR.exists():
        return []
    return sorted(path.stem for path in _DATASET_DIR.glob("*.json"))
