"""Regression tests for the routing linter's import and command-line contracts."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from swarm.tools import lint_routing_fields as lint

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "swarm/tools/lint_routing_fields.py"


def test_public_vocabulary_and_aliases():
    assert lint.VIOLATION_PATTERNS is lint.LEGACY_VIOLATION_PATTERNS
    assert lint.WARNING_PATTERNS is lint.LEGACY_WARNING_PATTERNS
    assert lint.VALID_ROUTING_DECISIONS == {
        "CONTINUE",
        "DETOUR",
        "INJECT_FLOW",
        "INJECT_NODES",
        "EXTEND_GRAPH",
    }
    assert lint.VALID_RECOMMENDED_ACTIONS == lint.VALID_ROUTING_DECISIONS | {
        "PROCEED",
        "RERUN",
        "BOUNCE",
        "FIX_ENV",
    }
    assert [name for _, name, _, _ in lint.NEW_ROUTING_VALIDATION_PATTERNS] == [
        "decision_field",
        "routing_field_yaml",
        "routing_field_json",
        "recommended_action_field",
        "recommended_action_json",
    ]
    assert len(lint.NEW_ROUTING_VALID_PATTERNS) == 5
    assert callable(lint.main)


def test_discovery_includes_skipped_paths_and_groups_by_extension(tmp_path):
    assert lint.CHECK_EXTENSIONS == {".md", ".yaml", ".yml", ".json", ".py", ".ts", ".tsx"}
    for ext in lint.CHECK_EXTENSIONS | {".txt", ".MD"}:
        (tmp_path / f"file{ext}").touch()
    skipped = tmp_path / "node_modules/example.md"
    skipped.parent.mkdir()
    skipped.touch()
    files = lint.find_files(tmp_path)
    assert files == [path for ext in lint.CHECK_EXTENSIONS for path in tmp_path.rglob(f"*{ext}")]
    assert skipped in files


@pytest.mark.parametrize(
    "name",
    [
        "node_modules/a.md",
        ".git/a.ts",
        "dist/a.json",
        "__pycache__/a.py",
        "lint_routing_fields.py",
        "swarm/runs/run/a.yaml",
        "any/run_state.json",
        "distribution.md",  # The legacy exclusions match substrings, not just components.
    ],
)
def test_skipped_before_read(name):
    path = Path(name)
    assert lint.should_skip_file(path)
    assert lint.check_file(path, check_new=True) == ([], [])


def test_only_the_linters_own_pattern_table_is_excluded(tmp_path, monkeypatch):
    monkeypatch.chdir(ROOT)
    table = Path("swarm/tools/routing_lint/patterns.py")
    assert table.is_file()
    for path in (table, ROOT / table):
        assert lint.should_skip_file(path)
        assert lint.check_file(path, check_new=True) == ([], [])

    other = tmp_path / table
    other.parent.mkdir(parents=True)
    other.write_text("route_to_flow: 9", encoding="utf-8")
    assert not lint.should_skip_file(other)
    issues, _ = lint.check_file(other)
    assert len(issues) == 1 and not issues[0].is_warning


def test_unreadable_and_unchecked_inputs(tmp_path, monkeypatch):
    assert lint.check_file(tmp_path / "missing.txt") == ([], [])
    path = tmp_path / "bad.md"
    path.write_bytes(b"route_to_flow: 1\xff")
    assert lint.check_file(path) == ([], [])

    def deny_read(*args, **kwargs):
        raise PermissionError

    monkeypatch.setattr(Path, "read_text", deny_read)
    assert lint.check_file(path) == ([], [])


def test_preserve_duplicate_matches_and_same_line_warning_rule(tmp_path):
    path = tmp_path / "input.md"
    long_line = "É ROUTE_TO_FLOW: 1|2|3|4|5|6|7 route_to_agent " + "x" * 100
    path.write_text(
        f"  {long_line}\n"
        '"route_to_agent": null\n'
        "route_to_flow # lint-routing: allow-legacy-mention\n"
        'route_to_agent "routing":"BAD"\n',
        encoding="utf-8",
    )
    issues, usages = lint.check_file(path, check_new=True)
    assert not usages
    assert [(v.line_num, v.is_warning, v.is_new_pattern_issue) for v in issues] == [
        (1, False, False),
        (1, False, False),
        (1, False, False),
        (2, True, False),
        (2, True, False),
        (3, True, False),  # No inline waiver on main.
        (4, True, False),
        (4, False, True),
    ]
    assert (
        issues[0]
        == issues[1]
        == lint.Violation(
            path,
            1,
            long_line[:100],
            "route_to_flow with numeric value (use routing: INJECT_FLOW + target instead)",
        )
    )
    assert issues[0].safe_line() == "?" + long_line[1:100]
    assert issues[2].pattern_desc.startswith("route_to_flow enum schema")
    assert issues[3].pattern_desc.startswith("route_to_agent null in JSON")


def test_v3_context_and_usage_are_independent_of_validation(tmp_path):
    path = tmp_path / "input.yaml"
    path.write_text(
        '{"decision":"OTHER"}\n'
        '{"decision":"OTHER","target":"foo-bar"}\n'
        "routing: SKIP\nrouting: NULL\nrouting: MERGE\n"
        '{"routing":"MERGE", "recommended_action":"NOPE"}\n'
        "recommended_action: DETOUR\nrecommended_action: RERUN\n"
        "routing: INJECT_FLOW\ninject_flow: plan\n"
        '{"decision":"CONTINUE"}\n',
        encoding="utf-8",
    )
    expected = [
        lint.RoutingUsage(path, 2, "target field for routing", '"target":"foo-bar"'),
        lint.RoutingUsage(path, 8, "valid recommended_action field", "RERUN"),
        lint.RoutingUsage(path, 9, "valid routing field", "INJECT_FLOW"),
        lint.RoutingUsage(path, 10, "inject_flow target", "inject_flow: plan"),
        lint.RoutingUsage(path, 11, "valid decision field", "CONTINUE"),
    ]
    assert lint.check_file(path) == ([], expected)
    issues, usages = lint.check_file(path, check_new=True)
    assert usages == expected
    assert [v.line_num for v in issues] == [2, 6, 6]
    assert all(v.is_new_pattern_issue and not v.is_warning for v in issues)


def run_cli(root, *flags, module=False):
    # Direct execution must also work away from the repository, without PYTHONPATH.
    entry = ["-m", "swarm.tools.lint_routing_fields"] if module else [str(SCRIPT)]
    return subprocess.run(
        [sys.executable, *entry, "--root", str(root), *flags],
        cwd=ROOT if module else root,
        env={key: value for key, value in os.environ.items() if key != "PYTHONPATH"},
        capture_output=True,
        timeout=15,
    )


def test_direct_script_keeps_extension_order_after_package_import(tmp_path, monkeypatch):
    # A cached frozenset constant can iterate differently from a source-compiled
    # one. Compare with the original literal in a fresh interpreter on this platform.
    monkeypatch.setenv("PYTHONHASHSEED", "1")
    extensions = subprocess.check_output(
        [sys.executable, "-c", 'print(*{".md", ".yaml", ".yml", ".json", ".py", ".ts", ".tsx"})'],
        text=True,
        timeout=15,
    ).split()
    (tmp_path / "CLAUDE.md").touch()
    (tmp_path / "docs").mkdir()
    for ext in extensions:
        (tmp_path / f"docs/a{ext}").write_text("route_to_flow", encoding="utf-8")

    result = run_cli(tmp_path)
    assert result.returncode == 0
    paths = [line for line in result.stdout.decode().splitlines() if line.endswith(":1")]
    assert paths == [f"  {Path('docs') / f'a{ext}'}:1" for ext in extensions]


@pytest.mark.parametrize(
    "content, statuses",
    [
        ("routing: CONTINUE", (0, 0, 0, 0)),
        ("route_to_flow", (0, 1, 0, 1)),
        ("route_to_agent: some-agent", (1, 1, 1, 1)),
        ("routing: UNKNOWN", (0, 0, 1, 1)),
    ],
)
def test_cli_status_matrix(tmp_path, content, statuses):
    (tmp_path / ".git").mkdir()
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/spec.md").write_text(content, encoding="utf-8")
    flags = [(), ("--strict",), ("--check-new",), ("--strict", "--check-new")]
    for args, status in zip(flags, statuses, strict=True):
        result = run_cli(tmp_path, *args)
        assert result.stderr == b""
        assert result.returncode == status


def test_non_repo_warning_is_on_stderr_even_in_strict_mode(tmp_path):
    result = run_cli(tmp_path, "--strict", "--check-new")
    assert result.returncode == 0
    assert result.stderr == f"Warning: {tmp_path} doesn't look like repo root{os.linesep}".encode()
    assert (
        result.stdout
        == ("\nSummary: 0 legacy errors, 0 malformed V3 errors, 0 warnings\n\nPASSED\n")
        .replace("\n", os.linesep)
        .encode()
    )


def test_scanning_another_checkout_ignores_only_the_matching_table(tmp_path):
    (tmp_path / "CLAUDE.md").touch()
    table = Path("swarm/tools/routing_lint/patterns.py")
    (tmp_path / table).parent.mkdir(parents=True)
    (tmp_path / table).write_bytes((ROOT / table).read_bytes())
    (tmp_path / "swarm/tools/lint_routing_fields.py").write_bytes(SCRIPT.read_bytes())
    result = run_cli(tmp_path, "--strict", "--check-new", "--show-usage")
    assert result.returncode == 0
    assert result.stderr == b""
    assert b"0 warnings" in result.stdout
    assert b"valid usages" not in result.stdout

    # An identical file at a different path is still a lint input.
    (tmp_path / "swarm/patterns.py").write_bytes((ROOT / table).read_bytes())
    result = run_cli(tmp_path, "--strict")
    assert result.returncode == 1
    assert str(Path("swarm/patterns.py")).encode() in result.stdout


def test_cli_exact_report_and_entry_points(tmp_path):
    (tmp_path / "CLAUDE.md").touch()
    for name, content in {
        "swarm/a.md": "route_to_flow\nrouting: DETOUR\nrouting: CONTINUE",
        "docs/b.yml": "é route_to_flow: 9\nroute_to_agent",
        ".claude/c.json": '{"routing":"MAYBE"}\nrouting: EXTEND_GRAPH',
        "tests/ignored.py": "route_to_flow: 3",
    }.items():
        path = tmp_path / name
        path.parent.mkdir()
        path.write_text(content, encoding="utf-8")

    # Captured before the split. Equal usage counts retain first-seen order.
    expected = f"""
============================================================
ERRORS: Legacy routing field patterns found
These deprecated patterns must be removed before merge.
Use V3 routing vocabulary instead (see --help for reference).
============================================================

  {Path("docs/b.yml")}:1
    Pattern: route_to_flow with numeric value (use routing: INJECT_FLOW + target instead)
    Line: ? route_to_flow: 9


============================================================
ERRORS: Malformed V3 routing patterns found
These patterns use V3 vocabulary but with invalid values.
============================================================

  {Path(".claude/c.json")}:1
    Issue: invalid routing value (must be CONTINUE|DETOUR|INJECT_FLOW|INJECT_NODES|EXTEND_GRAPH)
    Line: {{"routing":"MAYBE"}}


------------------------------------------------------------
WARNINGS: Transitional/legacy patterns found
Consider removing these fields entirely.
------------------------------------------------------------

  {Path("swarm/a.md")}:1
    Pattern: mention of deprecated route_to_flow (verify this is deprecation documentation)

  {Path("docs/b.yml")}:2
    Pattern: mention of deprecated route_to_agent (verify this is deprecation documentation)


============================================================
V3 ROUTING PATTERN USAGE
============================================================

  valid routing field: 3 occurrences
    - DETOUR: 1
    - CONTINUE: 1
    - EXTEND_GRAPH: 1


Summary: 1 legacy errors, 1 malformed V3 errors, 2 warnings
V3 routing patterns found: 3 valid usages

FAILED: Remove legacy patterns and fix malformed V3 patterns
"""
    for module in (False, True):
        result = run_cli(tmp_path, "--strict", "--check-new", "--show-usage", module=module)
        assert result.stderr == b""
        assert result.returncode == 1
        assert result.stdout == expected.replace("\n", os.linesep).encode()
