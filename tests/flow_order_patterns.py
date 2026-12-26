"""Path exclusions and regular expressions shared by the flow-order checks."""

import re
from pathlib import Path

# Patterns to exclude from scanning
EXCLUDE_PATTERNS = [
    "test_",  # Test files can have hardcoded lists for verification
    "__pycache__",
    ".pyc",
    "_archive",  # Archive directory contains legacy code
]

# Regex patterns to detect hardcoded flow order lists
# These patterns look for list literals containing flow names in order

# Pattern 1: Matches lists starting with ["signal", "plan", "build" ...
# This catches both 6-flow and 7-flow variants
FLOW_LIST_START_PATTERN = re.compile(
    r'\[\s*["\']signal["\']\s*,\s*["\']plan["\']\s*,\s*["\']build["\']',
    re.MULTILINE,
)

# Pattern 2: Matches inline lists with all 6 SDLC flows (missing review)
FLOW_LIST_6_PATTERN = re.compile(
    r'\[\s*["\']signal["\']\s*,\s*["\']plan["\']\s*,\s*["\']build["\']\s*,\s*'
    r'["\']gate["\']\s*,\s*["\']deploy["\']\s*,\s*["\']wisdom["\']\s*\]',
    re.MULTILINE,
)

# Pattern 3: Matches inline lists with all 7 SDLC flows (including review)
FLOW_LIST_7_PATTERN = re.compile(
    r'\[\s*["\']signal["\']\s*,\s*["\']plan["\']\s*,\s*["\']build["\']\s*,\s*'
    r'["\']review["\']\s*,\s*["\']gate["\']\s*,\s*["\']deploy["\']\s*,\s*'
    r'["\']wisdom["\']\s*\]',
    re.MULTILINE,
)

# Pattern 4: Tuple variants of the above
FLOW_TUPLE_START_PATTERN = re.compile(
    r'\(\s*["\']signal["\']\s*,\s*["\']plan["\']\s*,\s*["\']build["\']',
    re.MULTILINE,
)


def _should_exclude(filepath: Path) -> bool:
    """Check if a file should be excluded from scanning."""
    path_str = str(filepath)
    return any(pattern in path_str for pattern in EXCLUDE_PATTERNS)
