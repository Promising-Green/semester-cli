"""Score aggregation: weighted average and 4.0-scale GPA."""

from __future__ import annotations

from semester_cli.models import Course

# Common Chinese undergraduate score-to-GPA table (4.0 scale).
SCORE_TO_GPA: list[tuple[float, float]] = [
    (90, 4.0),
    (85, 3.7),
    (82, 3.3),
    (78, 3.0),
    (75, 2.7),
    (71, 2.3),
    (66, 2.0),
    (62, 1.7),
    (60, 1.0),
]


def score_to_gpa(score: float) -> float:
    """Convert a percentage score to a 4.0-scale grade point."""
    if not 0 <= score <= 100:
        raise ValueError(f"score must be in [0, 100], got {score}")
    for lower, point in SCORE_TO_GPA:
        if score >= lower:
            return point
    return 0.0


def summarize_scores(courses: list[Course]) -> tuple[int, float | None, float | None]:
    """Return (graded_count, weighted_average, weighted_gpa).

    Only courses with a recorded score take part in the calculation.
    When no course is graded yet, both averages are ``None``.
    """
    graded = [c for c in courses if c.score is not None]
    if not graded:
        return 0, None, None
    total_credit = sum(c.credit for c in graded)
    weighted_avg = sum(c.score * c.credit for c in graded) / total_credit
    weighted_gpa = sum(score_to_gpa(c.score) * c.credit for c in graded) / total_credit
    return len(graded), weighted_avg, weighted_gpa
