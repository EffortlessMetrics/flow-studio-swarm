"""Find routing lint inputs and apply the existing path exclusions."""

from __future__ import annotations

from pathlib import Path
from typing import List

# The pattern table was part of the self-excluded entry point before the split.
# Match only our own file, so unrelated files named patterns.py are still scanned.
_PATTERN_FILE = Path(__file__).resolve().with_name("patterns.py")

# Files/directories to skip
SKIP_PATTERNS = [
    "**/node_modules/**",
    "**/.git/**",
    "**/dist/**",
    "**/__pycache__/**",
    "**/lint_routing_fields.py",  # Don't lint ourselves
    "**/swarm/runs/**",  # Run artifacts use different state machine vocabulary
    "**/run_state.json",  # Stepwise state machine uses advance/terminate/error/loop
]


def should_skip_file(file_path: Path) -> bool:
    """Check if file should be skipped based on skip patterns."""
    path_str = str(file_path)
    if path_str.endswith(_PATTERN_FILE.name) and Path(path_str).resolve() == _PATTERN_FILE:
        return True

    for pattern in SKIP_PATTERNS:
        if pattern.replace("**/", "").replace("/**", "") in path_str:
            return True
    return False


def discover_files(root: Path, extensions: set[str]) -> List[Path]:
    """Group paths by extension, preserving the caller's iteration order."""
    files = []
    for ext in extensions:
        files.extend(root.rglob(f"*{ext}"))
    return files
