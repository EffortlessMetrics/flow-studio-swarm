"""Scan routing fields line by line and record findings and usage in encounter order."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from .patterns import (
    LEGACY_VIOLATION_PATTERNS,
    LEGACY_WARNING_PATTERNS,
    NEW_ROUTING_VALID_PATTERNS,
    NEW_ROUTING_VALIDATION_PATTERNS,
)


@dataclass
class Violation:
    file: Path
    line_num: int
    line: str
    pattern_desc: str
    is_warning: bool = False
    is_new_pattern_issue: bool = False  # True if this is a malformed V3 pattern

    def safe_line(self) -> str:
        """Return line with non-ASCII chars replaced for console output."""
        return self.line.encode("ascii", "replace").decode("ascii")


@dataclass
class RoutingUsage:
    """Track usage of new routing patterns for statistics."""

    file: Path
    line_num: int
    pattern_type: str
    value: str


def scan_file(file_path: Path, *, check_new: bool) -> Tuple[List[Violation], List[RoutingUsage]]:
    """Check a single file for routing field violations and new pattern usage.

    Args:
        file_path: Path to the file to check
        check_new: If True, also validate V3 routing patterns are well-formed

    Returns:
        Tuple of (violations, routing_usages)
    """
    violations = []
    usages = []

    try:
        content = file_path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, PermissionError):
        return [], []

    lines = content.split("\n")

    for line_num, line in enumerate(lines, start=1):
        # Check legacy violation patterns
        for pattern, desc in LEGACY_VIOLATION_PATTERNS:
            if re.search(pattern, line, re.IGNORECASE):
                violations.append(
                    Violation(
                        file=file_path,
                        line_num=line_num,
                        line=line.strip()[:100],  # Truncate long lines
                        pattern_desc=desc,
                        is_warning=False,
                        is_new_pattern_issue=False,
                    )
                )

        # Check legacy warning patterns (only if not already matched as violation)
        # Skip warnings if the line already has a violation to avoid duplicates
        line_has_violation = any(v.line_num == line_num for v in violations)
        if not line_has_violation:
            for pattern, desc in LEGACY_WARNING_PATTERNS:
                if re.search(pattern, line, re.IGNORECASE):
                    violations.append(
                        Violation(
                            file=file_path,
                            line_num=line_num,
                            line=line.strip()[:100],
                            pattern_desc=desc,
                            is_warning=True,
                            is_new_pattern_issue=False,
                        )
                    )

        # Check new routing patterns for validity (if enabled)
        if check_new:
            for pattern, name, is_invalid, desc in NEW_ROUTING_VALIDATION_PATTERNS:
                match = re.search(pattern, line)
                if match and is_invalid(match):
                    violations.append(
                        Violation(
                            file=file_path,
                            line_num=line_num,
                            line=line.strip()[:100],
                            pattern_desc=desc,
                            is_warning=False,
                            is_new_pattern_issue=True,
                        )
                    )

        # Track valid new routing pattern usage (for stats)
        for pattern, pattern_type in NEW_ROUTING_VALID_PATTERNS:
            match = re.search(pattern, line)
            if match:
                usages.append(
                    RoutingUsage(
                        file=file_path,
                        line_num=line_num,
                        pattern_type=pattern_type,
                        value=match.group(1) if match.lastindex else match.group(0),
                    )
                )

    return violations, usages
