"""Tests for GPA calculation."""

import pytest

from semester_cli.gpa import score_to_gpa, summarize_scores
from semester_cli.models import Course


class TestScoreToGpa:
    @pytest.mark.parametrize(
        "score,expected",
        [
            (100, 4.0),
            (95, 4.0),
            (90, 4.0),
            (85, 3.7),
            (82, 3.3),
            (78, 3.0),
            (75, 2.7),
            (71, 2.3),
            (66, 2.0),
            (62, 1.7),
            (60, 1.0),
            (59, 0.0),
            (0, 0.0),
        ],
    )
    def test_conversion_table(self, score, expected):
        assert score_to_gpa(score) == expected

    def test_out_of_range(self):
        with pytest.raises(ValueError, match="0, 100"):
            score_to_gpa(101)


class TestSummarizeScores:
    def test_no_graded_courses(self):
        count, avg, gpa = summarize_scores([Course(code="A1", name="X", credit=1)])
        assert (count, avg, gpa) == (0, None, None)

    def test_empty_list(self):
        assert summarize_scores([]) == (0, None, None)

    def test_ungraded_courses_ignored(self):
        courses = [
            Course(code="A1", name="X", credit=4, score=92),
            Course(code="A2", name="Y", credit=3),
        ]
        count, avg, gpa = summarize_scores(courses)
        assert count == 1
        assert avg == pytest.approx(92.0)
        assert gpa == pytest.approx(4.0)

    def test_credit_weighted(self):
        courses = [
            Course(code="A1", name="X", credit=4, score=90),  # gpa 4.0
            Course(code="A2", name="Y", credit=2, score=85),  # gpa 3.7
        ]
        count, avg, gpa = summarize_scores(courses)
        assert count == 2
        assert avg == pytest.approx((90 * 4 + 85 * 2) / 6)
        assert gpa == pytest.approx((4.0 * 4 + 3.7 * 2) / 6)
