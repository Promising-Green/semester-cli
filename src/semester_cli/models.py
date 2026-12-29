"""Data models for courses and homework assignments."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date


class ValidationError(ValueError):
    """Raised when user input fails validation."""


def parse_due_date(text: str) -> date:
    """Parse a YYYY-MM-DD string into a date."""
    try:
        return date.fromisoformat(text)
    except ValueError as exc:
        raise ValidationError(f"invalid date {text!r}, expected YYYY-MM-DD") from exc


@dataclass
class Course:
    """A course with a credit weight and an optional score."""

    code: str
    name: str
    credit: float
    score: float | None = None

    def __post_init__(self) -> None:
        self.code = self.code.strip()
        self.name = self.name.strip()
        if not self.code:
            raise ValidationError("course code must not be empty")
        if not self.name:
            raise ValidationError("course name must not be empty")
        if self.credit <= 0:
            raise ValidationError(f"credit must be positive, got {self.credit}")
        if self.score is not None and not 0 <= self.score <= 100:
            raise ValidationError(f"score must be in [0, 100], got {self.score}")

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> Course:
        return cls(
            code=data["code"],
            name=data["name"],
            credit=float(data["credit"]),
            score=None if data.get("score") is None else float(data["score"]),
        )


@dataclass
class Assignment:
    """A homework item with a deadline and completion flag."""

    id: int
    title: str
    course_code: str
    due: date
    done: bool = False

    def __post_init__(self) -> None:
        self.title = self.title.strip()
        self.course_code = self.course_code.strip()
        if self.id <= 0:
            raise ValidationError(f"assignment id must be positive, got {self.id}")
        if not self.title:
            raise ValidationError("assignment title must not be empty")
        if not self.course_code:
            raise ValidationError("course code must not be empty")

    def days_left(self, today: date | None = None) -> int:
        """Days from *today* until the due date (negative if overdue)."""
        return (self.due - (today or date.today())).days

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "course_code": self.course_code,
            "due": self.due.isoformat(),
            "done": self.done,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Assignment:
        return cls(
            id=int(data["id"]),
            title=data["title"],
            course_code=data["course_code"],
            due=parse_due_date(data["due"]),
            done=bool(data.get("done", False)),
        )


@dataclass
class SemesterData:
    """Root container for everything persisted in the JSON data file."""

    courses: list[Course] = field(default_factory=list)
    assignments: list[Assignment] = field(default_factory=list)
    next_assignment_id: int = 1

    def to_dict(self) -> dict:
        return {
            "courses": [c.to_dict() for c in self.courses],
            "assignments": [a.to_dict() for a in self.assignments],
            "next_assignment_id": self.next_assignment_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> SemesterData:
        return cls(
            courses=[Course.from_dict(c) for c in data.get("courses", [])],
            assignments=[Assignment.from_dict(a) for a in data.get("assignments", [])],
            next_assignment_id=int(data.get("next_assignment_id", 1)),
        )

    def find_course(self, code: str) -> Course | None:
        code = code.strip()
        for course in self.courses:
            if course.code == code:
                return course
        return None

    def find_assignment(self, assignment_id: int) -> Assignment | None:
        for assignment in self.assignments:
            if assignment.id == assignment_id:
                return assignment
        return None
