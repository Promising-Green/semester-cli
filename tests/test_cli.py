"""End-to-end tests for the CLI using click's CliRunner."""

import csv
from datetime import date

from click.testing import CliRunner

from semester_cli.cli import cli


def run(args, data_path):
    runner = CliRunner()
    return runner.invoke(cli, ["--data", str(data_path), *args], obj={})


def seed_course(data_path, code="MATH101", name="高等数学", credit=4):
    result = run(
        ["course", "add", name, "--code", code, "--credit", str(credit)], data_path
    )
    assert result.exit_code == 0
    return result


class TestCourseCommands:
    def test_add_and_list(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        result = run(["course", "list"], data)
        assert result.exit_code == 0
        assert "MATH101" in result.output
        assert "高等数学" in result.output

    def test_add_duplicate_code(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        result = run(
            ["course", "add", "另一门", "--code", "MATH101", "--credit", "2"], data
        )
        assert result.exit_code == 1
        assert "already exists" in result.output

    def test_score_records_value(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        result = run(["course", "score", "MATH101", "92"], data)
        assert result.exit_code == 0
        result = run(["course", "list"], data)
        assert "92" in result.output

    def test_score_unknown_course(self, tmp_path):
        data = tmp_path / "s.json"
        result = run(["course", "score", "NOPE", "90"], data)
        assert result.exit_code == 1
        assert "not found" in result.output

    def test_score_out_of_range(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        result = run(["course", "score", "MATH101", "120"], data)
        assert result.exit_code == 1
        assert "0, 100" in result.output

    def test_remove_with_pending_requires_force(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        run(["hw", "add", "作业", "--course", "MATH101", "--due", "2027-01-01"], data)
        result = run(["course", "remove", "MATH101"], data)
        assert result.exit_code == 1
        assert "unfinished" in result.output
        result = run(["course", "remove", "MATH101", "--force"], data)
        assert result.exit_code == 0
        result = run(["course", "list"], data)
        assert "No courses" in result.output


class TestHwCommands:
    def test_add_requires_existing_course(self, tmp_path):
        data = tmp_path / "s.json"
        result = run(
            ["hw", "add", "作业", "--course", "NOPE", "--due", "2027-01-01"], data
        )
        assert result.exit_code == 1
        assert "not found" in result.output

    def test_add_and_list_sorted_by_due(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        run(["hw", "add", "后到期", "--course", "MATH101", "--due", "2027-01-10"], data)
        run(["hw", "add", "先到期", "--course", "MATH101", "--due", "2027-01-02"], data)
        result = run(["hw", "list"], data)
        assert result.exit_code == 0
        assert result.output.index("先到期") < result.output.index("后到期")

    def test_invalid_due_date(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        result = run(
            ["hw", "add", "作业", "--course", "MATH101", "--due", "2027-13-99"], data
        )
        assert result.exit_code == 1
        assert "YYYY-MM-DD" in result.output

    def test_done_and_hide_finished(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        run(["hw", "add", "作业A", "--course", "MATH101", "--due", "2027-01-01"], data)
        result = run(["hw", "done", "1"], data)
        assert result.exit_code == 0
        result = run(["hw", "list"], data)
        assert "No pending" in result.output
        result = run(["hw", "list", "--all"], data)
        assert "作业A" in result.output

    def test_done_twice(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        run(["hw", "add", "作业A", "--course", "MATH101", "--due", "2027-01-01"], data)
        run(["hw", "done", "1"], data)
        result = run(["hw", "done", "1"], data)
        assert result.exit_code == 1
        assert "already done" in result.output

    def test_done_unknown_id(self, tmp_path):
        data = tmp_path / "s.json"
        result = run(["hw", "done", "99"], data)
        assert result.exit_code == 1
        assert "not found" in result.output


class TestReportAndExport:
    def test_report_empty(self, tmp_path):
        data = tmp_path / "s.json"
        result = run(["report"], data)
        assert result.exit_code == 0
        assert "no graded courses yet" in result.output

    def test_report_with_scores(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data, code="A1", name="X", credit=4)
        run(["course", "score", "A1", "90"], data)
        result = run(["report"], data)
        assert "Weighted average: 90.00" in result.output
        assert "GPA (4.0 scale): 4.00" in result.output

    def test_report_overdue(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        run(
            ["hw", "add", "过期作业", "--course", "MATH101", "--due", "2020-01-01"],
            data,
        )
        result = run(["report"], data)
        assert "overdue" in result.output

    def test_report_due_today(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        today = date.today().isoformat()
        run(["hw", "add", "今天截止", "--course", "MATH101", "--due", today], data)
        result = run(["report"], data)
        assert "due today" in result.output

    def test_export_csv(self, tmp_path):
        data = tmp_path / "s.json"
        seed_course(data)
        run(["hw", "add", "作业", "--course", "MATH101", "--due", "2027-01-01"], data)
        out = tmp_path / "out.csv"
        result = run(["export", "--csv", str(out)], data)
        assert result.exit_code == 0
        rows = list(csv.reader(out.open(encoding="utf-8")))
        assert rows[0][0] == "type"
        assert any(r[0] == "course" and r[2] == "MATH101" for r in rows)
        assert any(r[0] == "assignment" and r[6] == "作业" for r in rows)
