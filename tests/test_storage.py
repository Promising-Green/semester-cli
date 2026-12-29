"""Tests for JSON storage."""

import json

import pytest

from semester_cli.models import Course, SemesterData
from semester_cli.storage import StorageError, load_data, save_data


def test_missing_file_returns_empty(tmp_path):
    data = load_data(tmp_path / "absent.json")
    assert data.courses == []
    assert data.assignments == []


def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "semester.json"
    data = SemesterData(courses=[Course(code="A1", name="X", credit=2, score=80)])
    save_data(path, data)
    loaded = load_data(path)
    assert loaded.courses == data.courses
    assert loaded.next_assignment_id == 1


def test_saved_file_is_utf8_json(tmp_path):
    path = tmp_path / "semester.json"
    save_data(
        path, SemesterData(courses=[Course(code="A1", name="高等数学", credit=1)])
    )
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["courses"][0]["name"] == "高等数学"


def test_corrupt_json(tmp_path):
    path = tmp_path / "semester.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(StorageError, match="not valid JSON"):
        load_data(path)


def test_non_object_root(tmp_path):
    path = tmp_path / "semester.json"
    path.write_text("[1, 2, 3]", encoding="utf-8")
    with pytest.raises(StorageError, match="JSON object"):
        load_data(path)


def test_unexpected_structure(tmp_path):
    path = tmp_path / "semester.json"
    path.write_text(json.dumps({"courses": [{"nope": 1}]}), encoding="utf-8")
    with pytest.raises(StorageError, match="unexpected structure"):
        load_data(path)
