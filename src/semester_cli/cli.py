"""Command-line interface for semester-cli."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import click

from semester_cli.models import (
    Assignment,
    Course,
    ValidationError,
    parse_due_date,
)
from semester_cli.report import build_report, export_csv
from semester_cli.storage import StorageError, load_data, save_data

DEFAULT_DATA_FILE = "semester.json"


class SemesterGroup(click.Group):
    """Click group that turns domain errors into clean CLI messages."""

    def invoke(self, ctx: click.Context) -> object:
        try:
            return super().invoke(ctx)
        except (ValidationError, StorageError) as exc:
            raise click.ClickException(str(exc)) from exc


@click.group(cls=SemesterGroup)
@click.option(
    "--data",
    "data_path",
    default=DEFAULT_DATA_FILE,
    show_default=True,
    type=click.Path(path_type=Path),
    help="Path to the JSON data file.",
)
@click.pass_context
def cli(ctx: click.Context, data_path: Path) -> None:
    """Manage courses, homework deadlines and GPA."""
    ctx.ensure_object(dict)
    ctx.obj["path"] = data_path


@cli.group()
def course() -> None:
    """Manage courses."""


@course.command("add")
@click.argument("name")
@click.option("--code", required=True, help="Unique course code, e.g. MATH101.")
@click.option("--credit", required=True, type=float, help="Credit weight (> 0).")
@click.pass_context
def course_add(ctx: click.Context, name: str, code: str, credit: float) -> None:
    """Add a new course."""
    path: Path = ctx.obj["path"]
    data = load_data(path)
    if data.find_course(code) is not None:
        raise click.ClickException(f"course {code!r} already exists")
    data.courses.append(Course(code=code, name=name, credit=credit))
    save_data(path, data)
    click.echo(f"Added course {code}: {name} ({credit:g} credits)")


@course.command("list")
@click.pass_context
def course_list(ctx: click.Context) -> None:
    """List all courses."""
    path: Path = ctx.obj["path"]
    data = load_data(path)
    if not data.courses:
        click.echo("No courses yet. Add one with: sem course add")
        return
    click.echo(f"{'CODE':<12}{'NAME':<16}{'CREDIT':>6}{'SCORE':>8}")
    for c in data.courses:
        score = "-" if c.score is None else f"{c.score:g}"
        click.echo(f"{c.code:<12}{c.name:<16}{c.credit:>6g}{score:>8}")


@course.command("score")
@click.argument("code")
@click.argument("score", type=float)
@click.pass_context
def course_score(ctx: click.Context, code: str, score: float) -> None:
    """Record the final score (0-100) for a course."""
    path: Path = ctx.obj["path"]
    data = load_data(path)
    target = data.find_course(code)
    if target is None:
        raise click.ClickException(f"course {code!r} not found")
    if not 0 <= score <= 100:
        raise click.ClickException(f"score must be in [0, 100], got {score}")
    target.score = score
    save_data(path, data)
    click.echo(f"Recorded score for {code}: {score:g}")


@course.command("remove")
@click.argument("code")
@click.option(
    "--force", is_flag=True, help="Remove even if unfinished homework exists."
)
@click.pass_context
def course_remove(ctx: click.Context, code: str, force: bool) -> None:
    """Remove a course and all of its assignments."""
    path: Path = ctx.obj["path"]
    data = load_data(path)
    target = data.find_course(code)
    if target is None:
        raise click.ClickException(f"course {code!r} not found")
    pending = [a for a in data.assignments if a.course_code == code and not a.done]
    if pending and not force:
        raise click.ClickException(
            f"course {code!r} has {len(pending)} unfinished assignment(s); "
            "use --force to remove it anyway"
        )
    data.courses.remove(target)
    data.assignments = [a for a in data.assignments if a.course_code != code]
    save_data(path, data)
    click.echo(f"Removed course {code} and its assignments")


@cli.group()
def hw() -> None:
    """Manage homework assignments."""


@hw.command("add")
@click.argument("title")
@click.option(
    "--course",
    "course_code",
    required=True,
    help="Course code the homework belongs to.",
)
@click.option("--due", required=True, help="Due date in YYYY-MM-DD.")
@click.pass_context
def hw_add(ctx: click.Context, title: str, course_code: str, due: str) -> None:
    """Add a homework assignment."""
    path: Path = ctx.obj["path"]
    data = load_data(path)
    if data.find_course(course_code) is None:
        raise click.ClickException(f"course {course_code!r} not found")
    assignment = Assignment(
        id=data.next_assignment_id,
        title=title,
        course_code=course_code,
        due=parse_due_date(due),
    )
    data.assignments.append(assignment)
    data.next_assignment_id += 1
    save_data(path, data)
    click.echo(f"Added assignment #{assignment.id}: {title} (due {assignment.due})")


@hw.command("list")
@click.option("--all", "show_all", is_flag=True, help="Include finished assignments.")
@click.pass_context
def hw_list(ctx: click.Context, show_all: bool) -> None:
    """List assignments sorted by due date."""
    path: Path = ctx.obj["path"]
    data = load_data(path)
    items = (
        data.assignments if show_all else [a for a in data.assignments if not a.done]
    )
    items = sorted(items, key=lambda a: (a.due, a.id))
    if not items:
        click.echo("No assignments." if show_all else "No pending assignments.")
        return
    click.echo(f"{'ID':>4}  {'COURSE':<12}{'DUE':<12}{'LEFT':>5}  TITLE")
    today = date.today()
    for a in items:
        left = a.days_left(today)
        mark = "done" if a.done else f"{left}d"
        click.echo(
            f"{a.id:>4}  {a.course_code:<12}{a.due.isoformat():<12}{mark:>5}  {a.title}"
        )


@hw.command("done")
@click.argument("assignment_id", type=int)
@click.pass_context
def hw_done(ctx: click.Context, assignment_id: int) -> None:
    """Mark an assignment as finished."""
    path: Path = ctx.obj["path"]
    data = load_data(path)
    target = data.find_assignment(assignment_id)
    if target is None:
        raise click.ClickException(f"assignment #{assignment_id} not found")
    if target.done:
        raise click.ClickException(f"assignment #{assignment_id} is already done")
    target.done = True
    save_data(path, data)
    click.echo(f"Marked assignment #{assignment_id} as done")


@cli.command("report")
@click.pass_context
def report(ctx: click.Context) -> None:
    """Show a semester overview: deadlines and score summary."""
    path: Path = ctx.obj["path"]
    data = load_data(path)
    click.echo(build_report(data))


@cli.command("export")
@click.option(
    "--csv",
    "csv_path",
    required=True,
    type=click.Path(path_type=Path),
    help="Destination CSV file.",
)
@click.pass_context
def export(ctx: click.Context, csv_path: Path) -> None:
    """Export courses and assignments to a CSV file."""
    path: Path = ctx.obj["path"]
    data = load_data(path)
    count = export_csv(data, csv_path)
    click.echo(f"Exported {count} row(s) to {csv_path}")


def main() -> None:
    """Console-script entry point."""
    cli(obj={})


if __name__ == "__main__":
    main()
