#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lint_routing_fields.py - Detect legacy routing patterns and validate V3 routing vocabulary

=== LEGACY PATTERNS (VIOLATIONS) ===
This lint prevents reintroduction of deprecated routing fields:
- route_to_flow: 1|2|3|4|5|6|7|null (enum-based flow routing)
- route_to_agent: <agent-name> (direct agent specification)

=== V3 ROUTING VOCABULARY ===
The V3 architecture uses graph-native routing with the following vocabulary:

ROUTING DECISIONS (used in "decision" or "routing" fields):
- CONTINUE: Proceed on golden path (default; no intervention needed)
- DETOUR: Inject sidequest chain (e.g., lint fix, dep update)
- INJECT_FLOW: Insert entire flow (e.g., Flow 3 calling Flow 8 rebase)
- INJECT_NODES: Insert ad-hoc nodes (novel requirements not covered by flows)
- EXTEND_GRAPH: Propose graph patch (Wisdom suggests SOP evolution)

RECOMMENDED ACTIONS (used in "recommended_action" field):
Action vocabulary:
- PROCEED: Work is complete; continue to next step/flow
- RERUN: Retry current step/flow with same inputs
- BOUNCE: Route to different step/flow for remediation
- FIX_ENV: Environment issue; human intervention needed

Agents can also use routing decisions directly as recommended_action:
- CONTINUE, DETOUR, INJECT_FLOW, INJECT_NODES, EXTEND_GRAPH

ROUTING FIELDS:
- "decision": Routing decision enum (CONTINUE|DETOUR|INJECT_FLOW|INJECT_NODES|EXTEND_GRAPH)
- "routing": Same as decision, used in some contexts
- "target": Target flow/node for non-CONTINUE decisions
- "inject_flow": Target flow name when routing is INJECT_FLOW
- "recommended_action": Agent's recommendation (PROCEED|RERUN|BOUNCE|FIX_ENV)

ARCHITECTURE:
- Navigator selects from SidequestCatalog based on recommended_action + handoff summary
- MacroNavigator handles cross-flow routing via constraint DSL
- Agents describe issues and recommend actions; they don't specify destinations directly

See docs/ROUTING_PROTOCOL.md for the full V3 routing contract.

Usage:
    python swarm/tools/lint_routing_fields.py [--strict] [--check-new]

Exit codes:
    0 - No violations found
    1 - Violations found (or --strict and warnings found)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Tuple

# Direct invocation from outside the checkout has only swarm/tools on sys.path.
if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from swarm.tools.routing_lint.discovery import (
    SKIP_PATTERNS,
    discover_files,
    should_skip_file,
)
from swarm.tools.routing_lint.patterns import (
    LEGACY_VIOLATION_PATTERNS,
    LEGACY_WARNING_PATTERNS,
    NEW_ROUTING_VALID_PATTERNS,
    NEW_ROUTING_VALIDATION_PATTERNS,
    VALID_RECOMMENDED_ACTIONS,
    VALID_ROUTING_DECISIONS,
    VIOLATION_PATTERNS,
    WARNING_PATTERNS,
)
from swarm.tools.routing_lint.scan import RoutingUsage, Violation, scan_file

__all__ = [
    "CHECK_EXTENSIONS",
    "SKIP_PATTERNS",
    "LEGACY_VIOLATION_PATTERNS",
    "LEGACY_WARNING_PATTERNS",
    "NEW_ROUTING_VALIDATION_PATTERNS",
    "NEW_ROUTING_VALID_PATTERNS",
    "VALID_RECOMMENDED_ACTIONS",
    "VALID_ROUTING_DECISIONS",
    "VIOLATION_PATTERNS",
    "WARNING_PATTERNS",
    "RoutingUsage",
    "Violation",
    "check_file",
    "find_files",
    "should_skip_file",
    "main",
]


# Keep this literal in the entry point. Python can iterate a set loaded from
# cached bytecode in a different order than the same set compiled from source.
CHECK_EXTENSIONS = {".md", ".yaml", ".yml", ".json", ".py", ".ts", ".tsx"}


def find_files(root: Path) -> List[Path]:
    """Find all files to check."""
    return discover_files(root, CHECK_EXTENSIONS)


def check_file(
    file_path: Path, check_new: bool = False
) -> Tuple[List[Violation], List[RoutingUsage]]:
    """Check an eligible file for legacy fields, optional V3 issues and routing usage."""
    if file_path.suffix not in CHECK_EXTENSIONS or should_skip_file(file_path):
        return [], []
    return scan_file(file_path, check_new=check_new)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Lint for deprecated routing patterns and validate V3 routing vocabulary",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
V3 Routing Vocabulary:

  ROUTING DECISIONS (decision/routing fields):
    CONTINUE, DETOUR, INJECT_FLOW, INJECT_NODES, EXTEND_GRAPH

  RECOMMENDED ACTIONS (recommended_action field):
    Action vocabulary: PROCEED, RERUN, BOUNCE, FIX_ENV
    Routing vocabulary: CONTINUE, DETOUR, INJECT_FLOW, INJECT_NODES, EXTEND_GRAPH

See docs/ROUTING_PROTOCOL.md for the full routing contract.
        """,
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as errors",
    )
    parser.add_argument(
        "--check-new",
        action="store_true",
        help="Also validate that V3 routing patterns are well-formed",
    )
    parser.add_argument(
        "--show-usage",
        action="store_true",
        help="Show statistics about V3 routing pattern usage",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.cwd(),
        help="Root directory to scan",
    )
    return parser.parse_args()


def _print_usage(all_usages: list[RoutingUsage]) -> None:
    print(f"\n{'=' * 60}")
    print("V3 ROUTING PATTERN USAGE")
    print(f"{'=' * 60}\n")

    # Group by pattern type
    usage_by_type: dict = {}
    for usage in all_usages:
        if usage.pattern_type not in usage_by_type:
            usage_by_type[usage.pattern_type] = []
        usage_by_type[usage.pattern_type].append(usage)

    for pattern_type, usages in sorted(usage_by_type.items()):
        print(f"  {pattern_type}: {len(usages)} occurrences")
        # Count values
        value_counts: dict = {}
        for u in usages:
            value_counts[u.value] = value_counts.get(u.value, 0) + 1
        for value, count in sorted(value_counts.items(), key=lambda x: -x[1]):
            print(f"    - {value}: {count}")
    print()


def _report(
    root: Path,
    all_violations: list[Violation],
    all_usages: list[RoutingUsage],
    *,
    strict: bool,
    show_usage: bool,
) -> int:
    # Categorize violations
    legacy_errors = [v for v in all_violations if not v.is_warning and not v.is_new_pattern_issue]
    new_pattern_errors = [v for v in all_violations if v.is_new_pattern_issue]
    warnings = [v for v in all_violations if v.is_warning]

    # Print legacy errors
    if legacy_errors:
        print(f"\n{'=' * 60}")
        print("ERRORS: Legacy routing field patterns found")
        print("These deprecated patterns must be removed before merge.")
        print("Use V3 routing vocabulary instead (see --help for reference).")
        print(f"{'=' * 60}\n")

        for v in legacy_errors:
            rel_path = v.file.relative_to(root)
            print(f"  {rel_path}:{v.line_num}")
            print(f"    Pattern: {v.pattern_desc}")
            print(f"    Line: {v.safe_line()}")
            print()

    # Print new pattern errors (malformed V3 patterns)
    if new_pattern_errors:
        print(f"\n{'=' * 60}")
        print("ERRORS: Malformed V3 routing patterns found")
        print("These patterns use V3 vocabulary but with invalid values.")
        print(f"{'=' * 60}\n")

        for v in new_pattern_errors:
            rel_path = v.file.relative_to(root)
            print(f"  {rel_path}:{v.line_num}")
            print(f"    Issue: {v.pattern_desc}")
            print(f"    Line: {v.safe_line()}")
            print()

    # Print warnings
    if warnings:
        print(f"\n{'-' * 60}")
        print("WARNINGS: Transitional/legacy patterns found")
        print("Consider removing these fields entirely.")
        print(f"{'-' * 60}\n")

        for v in warnings:
            rel_path = v.file.relative_to(root)
            print(f"  {rel_path}:{v.line_num}")
            print(f"    Pattern: {v.pattern_desc}")
            print()

    if show_usage and all_usages:
        _print_usage(all_usages)

    # Summary
    total_errors = len(legacy_errors) + len(new_pattern_errors)
    print(
        f"\nSummary: {len(legacy_errors)} legacy errors, {len(new_pattern_errors)} malformed V3 errors, {len(warnings)} warnings"
    )

    if all_usages:
        print(f"V3 routing patterns found: {len(all_usages)} valid usages")

    # Exit code
    if total_errors > 0:
        if legacy_errors and new_pattern_errors:
            print("\nFAILED: Remove legacy patterns and fix malformed V3 patterns")
        elif legacy_errors:
            print("\nFAILED: Remove legacy routing patterns")
        else:
            print("\nFAILED: Fix malformed V3 routing patterns")
        return 1
    elif strict and warnings:
        print("\nFAILED (strict mode): Remove transitional patterns")
        return 1
    else:
        print("\nPASSED")
        return 0


def main():
    args = _parse_args()

    # Find repo root (look for CLAUDE.md or .git)
    root = args.root
    if not (root / "CLAUDE.md").exists() and not (root / ".git").exists():
        print(f"Warning: {root} doesn't look like repo root", file=sys.stderr)

    # Scan specific directories
    scan_dirs = ["swarm", "docs", ".claude"]
    all_violations = []
    all_usages = []

    for scan_dir in scan_dirs:
        dir_path = root / scan_dir
        if dir_path.exists():
            files = find_files(dir_path)
            for file in files:
                violations, usages = check_file(file, check_new=args.check_new)
                all_violations.extend(violations)
                all_usages.extend(usages)

    return _report(root, all_violations, all_usages, strict=args.strict, show_usage=args.show_usage)


if __name__ == "__main__":
    sys.exit(main())
