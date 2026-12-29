"""Tests for course and assignment models."""

from datetime import date

import pytest

from semester_cli.models import (
    Assignment,
    Course,
    SemesterData,
    ValidationError,
    parse_due_date,
)


class TestParseDueDate:
    def test_valid_date(self):
        assert parse_due_date("2027-01-05") == date(2027, 1, 5)

    @pytest.mark.parametrize(
        "text", ["", "2027-13-01", "05-01-2027", "2027/01/05", "not-a-date"]
    )
    def test_invalid_date(self, text):
        with pytest.raises(ValidationError, match="expected YYYY-MM-DD"):
            parse_due_date(text)


class TestCourse:
    def test_basic_fields(self):
        c = Course(code="MATH101", name="高等数学", credit=4)
        assert c.score is None
        assert c.to_dict()["code"] == "MATH101"

    def test_strips_whitespace(self):
        c = Course(code="  CS101  ", name="  程序设计  ", credit=3)
        assert c.code == "CS101"
        assert c.name == "程序设计"

    def test_round_trip(self):
        c = Course(code="A1", name="X", credit=2.5, score=88)
        assert Course.from_dict(c.to_dict()) == c

    def test_empty_code(self):
        with pytest.raises(ValidationError, match="code"):
            Course(code="  ", name="X", credit=1)

    def test_empty_name(self):
        with pytest.raises(ValidationError, match="name"):
            Course(code="A1", name="", credit=1)

    def test_zero_credit(self):
        with pytest.raises(ValidationError, match="credit"):
            Course(code="A1", name="X", credit=0)

    def test_negative_credit(self):
        with pytest.raises(ValidationError, match="credit"):
            Course(code="A1", name="X", credit=-1)

    def test_score_out_of_range(self):
        with pytest.raises(ValidationError, match="score"):
            Course(code="A1", name="X", credit=1, score=101)

    def test_score_zero_and_hundred_allowed(self):
        assert Course(code="A1", name="X", credit=1, score=0).score == 0
        assert Course(code="A1", name="X", credit=1, score=100).score == 100


class TestAssignment:
    def test_days_left(self):
        a = Assignment(id=1, title="作业", course_code="A1", due=date(2027, 1, 10))
        assert a.days_left(date(2027, 1, 8)) == 2
        assert a.days_left(date(2027, 1, 10)) == 0
        assert a.days_left(date(2027, 1, 12)) == -2

    def test_round_trip(self):
        a = Assignment(
            id=3, title="实验", course_code="B2", due=date(2026, 12, 30), done=True
        )
        assert Assignment.from_dict(a.to_dict()) == a

    def test_invalid_id(self):
        with pytest.raises(ValidationError, match="id"):
            Assignment(id=0, title="X", course_code="A1", due=date(2027, 1, 1))

    def test_empty_title(self):
        with pytest.raises(ValidationError, match="title"):
            Assignment(id=1, title=" ", course_code="A1", due=date(2027, 1, 1))


class TestSemesterData:
    def test_find_course(self):
        data = SemesterData(courses=[Course(code="A1", name="X", credit=1)])
        assert data.find_course("A1") is not None
        assert data.find_course("A2") is None

    def test_find_assignment(self):
        data = SemesterData(
            assignments=[
                Assignment(id=7, title="T", course_code="A1", due=date(2027, 1, 1))
            ]
        )
        assert data.find_assignment(7) is not None
        assert data.find_assignment(8) is None

    def test_from_dict_defaults(self):
        data = SemesterData.from_dict({})
        assert data.courses == []
        assert data.assignments == []
        assert data.next_assignment_id == 1

    def test_round_trip(self):
        data = SemesterData(
            courses=[Course(code="A1", name="X", credit=1, score=90)],
            assignments=[
                Assignment(id=1, title="T", course_code="A1", due=date(2027, 1, 1))
            ],
            next_assignment_id=2,
        )
        assert SemesterData.from_dict(data.to_dict()).to_dict() == data.to_dict()
