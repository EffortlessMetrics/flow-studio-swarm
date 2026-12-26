"""Find routing lint inputs and apply the existing path exclusions."""

from __future__ import annotations

from pathlib import Path
from typing import List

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
    for pattern in SKIP_PATTERNS:
        if pattern.replace("**/", "").replace("/**", "") in path_str:
            return True

    # The rule table used to be inside the self-excluded entry point. With
    # --root targeting another checkout, exempt only the same table at its
    # expected path, never arbitrary files with the same name.
    if not path_str.endswith(_PATTERN_FILE.name):
        return False
    path = Path(path_str).resolve()
    if path == _PATTERN_FILE:
        return True
    if not path.match("swarm/tools/routing_lint/patterns.py"):
        return False
    try:
        return path.read_bytes() == _PATTERN_FILE.read_bytes()
    except OSError:
        # Leave unreadable inputs to the scanner's normal error handling.
        return False


def discover_files(root: Path, extensions: set[str]) -> List[Path]:
    """Group paths by extension, preserving the caller's iteration order."""
    files = []
    for ext in extensions:
        files.extend(root.rglob(f"*{ext}"))
    return files
