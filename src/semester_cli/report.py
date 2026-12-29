"""Report rendering and CSV export."""

from __future__ import annotations

import csv
from datetime import date

from semester_cli.gpa import summarize_scores
from semester_cli.models import SemesterData


def build_report(data: SemesterData, today: date | None = None) -> str:
    """Render a plain-text semester overview."""
    today = today or date.today()
    graded, avg, gpa = summarize_scores(data.courses)
    lines = [
        "== semester-cli report ==",
        f"Courses: {len(data.courses)} ({graded} graded)",
        f"Assignments: {len(data.assignments)} "
        f"({sum(1 for a in data.assignments if a.done)} done, "
        f"{sum(1 for a in data.assignments if not a.done)} pending)",
    ]
    if avg is None:
        lines.append("Score: no graded courses yet")
    else:
        lines.append(f"Weighted average: {avg:.2f}")
        lines.append(f"GPA (4.0 scale): {gpa:.2f}")
    pending = sorted(
        (a for a in data.assignments if not a.done), key=lambda a: (a.due, a.id)
    )
    if pending:
        lines.append("")
        lines.append("Pending deadlines:")
        for a in pending:
            left = a.days_left(today)
            if left < 0:
                status = f"overdue {-left}d"
            elif left == 0:
                status = "due today"
            else:
                status = f"{left}d left"
            lines.append(
                f"  #{a.id} [{a.course_code}] {a.title} - due {a.due} ({status})"
            )
    return "\n".join(lines)


def export_csv(data: SemesterData, path) -> int:
    """Write courses and assignments to *path* as CSV. Return row count."""
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(
            ["type", "id", "code", "name", "credit", "score", "title", "due", "done"]
        )
        for c in data.courses:
            writer.writerow(
                [
                    "course",
                    "",
                    c.code,
                    c.name,
                    c.credit,
                    "" if c.score is None else c.score,
                    "",
                    "",
                    "",
                ]
            )
        for a in data.assignments:
            writer.writerow(
                [
                    "assignment",
                    a.id,
                    a.course_code,
                    "",
                    "",
                    "",
                    a.title,
                    a.due.isoformat(),
                    int(a.done),
                ]
            )
    return len(data.courses) + len(data.assignments)
