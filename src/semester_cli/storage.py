"""JSON persistence for semester data."""

from __future__ import annotations

import json
from pathlib import Path

from semester_cli.models import SemesterData


class StorageError(ValueError):
    """Raised when the data file cannot be read or written."""


def load_data(path: Path) -> SemesterData:
    """Load semester data from *path*; return empty data if the file is missing."""
    if not path.exists():
        return SemesterData()
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, UnicodeDecodeError) as exc:
        raise StorageError(f"cannot read data file {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise StorageError(f"data file {path} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise StorageError(f"data file {path} must contain a JSON object")
    try:
        return SemesterData.from_dict(data)
    except (KeyError, TypeError, ValueError) as exc:
        raise StorageError(f"data file {path} has unexpected structure: {exc}") from exc


def save_data(path: Path, data: SemesterData) -> None:
    """Write *data* to *path* as pretty-printed UTF-8 JSON."""
    try:
        path.write_text(
            json.dumps(data.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        raise StorageError(f"cannot write data file {path}: {exc}") from exc
