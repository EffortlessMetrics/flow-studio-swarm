"""System, user, output and SDK specifications for a compiled prompt."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Tuple


@dataclass(frozen=True)
class SystemPromptSpec:
    """Compiled system prompt specification."""

    preset: str  # "default", "claude_code", "minimal", "custom"
    preset_content: str  # Resolved preset content
    append: str  # Station identity + invariants
    combined: str  # Final combined system prompt
    invariants: Tuple[str, ...]  # Explicit invariants
    tone: str  # "neutral", "analytical", "critical", "supportive"
    scent_trail: str  # Wisdom from previous runs


@dataclass(frozen=True)
class UserPromptSpec:
    """Compiled user prompt specification."""

    objective: str  # Primary objective
    scope: str  # Scope constraint
    context_section: str  # Compiled context pointers
    guidelines: str  # Compiled guidelines from fragments
    finalization_instructions: str  # Handoff file instructions
    combined: str  # Final combined user prompt


@dataclass(frozen=True)
class OutputFormatSpec:
    """Output format specification for handoff envelope."""

    handoff_path: str  # Resolved path
    schema_ref: str  # Path to JSON schema
    required_fields: Tuple[str, ...]  # Required envelope fields
    status_values: Tuple[str, ...]  # Valid status values
    example: Dict[str, Any]  # Example envelope


@dataclass(frozen=True)
class SdkOptionsSpec:
    """SDK options for Claude execution."""

    model: str  # Full model ID
    model_tier: str  # Shorthand tier
    permission_mode: str  # "default", "acceptEdits", "plan", "bypassPermissions"
    allowed_tools: Tuple[str, ...]  # Explicit tool list
    denied_tools: Tuple[str, ...]  # Denied tools
    tool_profile: str  # Tool profile name
    max_turns: int  # Maximum conversation turns
    sandbox_enabled: bool  # Sandbox mode
    cwd: str  # Working directory
