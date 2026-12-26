"""Traceability, fragment references and verification contracts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class TraceabilitySpec:
    """Traceability metadata for audit trail."""

    station_id: str
    station_version: int
    template_id: str  # Optional template reference
    template_version: int
    flow_id: str
    flow_version: int
    flow_key: str
    step_id: str
    prompt_hash: str  # SHA-256 truncated
    compiled_at: str  # ISO timestamp
    compiler_version: str
    run_id: str  # Optional run correlation
    iteration: int  # Microloop iteration


@dataclass(frozen=True)
class FragmentReference:
    """Reference to a loaded fragment for audit."""

    path: str
    hash: str  # Content hash
    version: str  # Optional version


@dataclass(frozen=True)
class VerificationCommand:
    """Command for post-execution verification."""

    command: str
    success_pattern: str
    timeout_seconds: int
    description: str


@dataclass(frozen=True)
class VerificationSpec:
    """Post-execution verification requirements."""

    required_artifacts: Tuple[str, ...]
    verification_commands: Tuple[VerificationCommand, ...]
    gate_status_on_fail: str  # "UNVERIFIED" or "BLOCKED"
