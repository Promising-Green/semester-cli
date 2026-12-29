# semester-cli

一个帮助大学生管理**课程、作业截止日期与成绩**的命令行工具。

学期里课程多、DDL 散、成绩录入后还想马上看到加权学分绩——`semester-cli` 把这三件事收进一个本地 JSON 文件和一组简单命令里，开箱即用。

## 功能说明

| 命令 | 作用 |
| --- | --- |
| `sem course add` | 新增课程（课程号、名称、学分） |
| `sem course list` | 列出全部课程与已录入成绩 |
| `sem course score` | 录入某门课的最终成绩（0–100） |
| `sem course remove` | 删除课程及其作业（有未完成作业时需 `--force`） |
| `sem hw add` | 新增作业并指定所属课程与截止日期 |
| `sem hw list` | 按截止日期排序列出待办作业（含倒计时） |
| `sem hw done` | 把某个作业标记为完成 |
| `sem report` | 一键周报：待办 DDL + 完成统计 + 加权学分绩 / 绩点 |
| `sem export` | 导出课程与作业为 CSV |

**典型使用场景：** 开学录入课程 → 平时随手记作业 DDL → 每周看一次 `sem report` → 期末录完成绩自动算加权学分绩和 4.0 绩点 → 导出 CSV 存档。

## 安装与运行

**环境要求：** Python 3.12+，推荐用 [uv](https://docs.astral.sh/uv/) 管理环境。

```bash
git clone https://github.com/Promising-Green/semester-cli.git
cd semester-cli
uv sync
```

安装为命令行工具：

```bash
uv tool install .
# 之后在任意目录直接使用
sem --help
```

或不安装、直接以模块方式运行：

```bash
uv run sem --help
```

数据默认保存在当前目录的 `semester.json`（已在 `.gitignore` 中忽略）。可用 `--data` 指定其他路径：

```bash
sem --data ~/2026-fall.json report
```

## 使用示例

从零开始的一条龙（可直接复制执行）：

```bash
# 1. 建课
sem course add 高等数学 --code MATH101 --credit 4
sem course add 线性代数 --code MATH102 --credit 3

# 2. 记作业
sem hw add 习题3.1 --course MATH101 --due 2027-01-05
sem hw add 实验报告 --course MATH102 --due 2026-12-30

# 3. 看待办（按截止日期排序，带倒计时）
sem hw list

# 4. 完成一个
sem hw done 1

# 5. 期末录成绩
sem course score MATH101 92
sem course score MATH102 85

# 6. 看周报
sem report
```

`sem report` 输出示例：

```text
== semester-cli report ==
Courses: 2 (2 graded)
Assignments: 2 (1 done, 1 pending)
Weighted average: 89.67
GPA (4.0 scale): 3.90

Pending deadlines:
  #2 [MATH102] 实验报告 - due 2026-12-30 (2d left)
```

**成绩换算说明（4.0 绩点）：**

| 百分制 | 绩点 |
| --- | --- |
| 90–100 | 4.0 |
| 85–89 | 3.7 |
| 82–84 | 3.3 |
| 78–81 | 3.0 |
| 75–77 | 2.7 |
| 71–74 | 2.3 |
| 66–70 | 2.0 |
| 62–65 | 1.7 |
| 60–61 | 1.0 |
| < 60 | 0 |

加权学分绩 = Σ(成绩 × 学分) / Σ学分；加权绩点同样按学分加权。只统计已录成绩的课程。

## 开发与测试

```bash
# 运行自动化测试
uv run pytest

# 查看覆盖率
uv run pytest --cov=semester_cli --cov-branch --cov-report=term-missing

# 静态检查与格式检查
uv run ruff check .
uv run ruff format --check .

# 提交前自动检查（已配置 pre-commit）
uv run pre-commit install
uv run pre-commit run --all-files
```

项目结构：

```text
src/semester_cli/
  cli.py       # click 命令行入口
  models.py    # Course / Assignment 数据模型
  storage.py   # JSON 读写
  gpa.py       # 加权学分绩与绩点计算
  report.py    # 周报渲染与 CSV 导出
tests/         # pytest 自动化测试
```

持续集成由 GitHub Actions 在每次 push / PR 时自动执行测试、Ruff 检查并构建 wheel 与 sdist。

## 开源许可证

本项目使用 [MIT License](LICENSE)。
