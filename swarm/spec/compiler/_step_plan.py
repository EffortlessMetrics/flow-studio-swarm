"""Compiled step plan and its serialized representation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Tuple

from swarm.spec.types import VerificationRequirements

from ._references import FragmentReference

# Compiler version for traceability
COMPILER_VERSION = "1.0.0"


@dataclass(frozen=True)
class StepPlan:
    """Compiled plan for a single step, ready for SDK execution."""

    step_id: str
    station_id: str
    system_prompt: str  # Combined system prompt
    user_prompt: str  # Combined user prompt
    allowed_tools: Tuple[str, ...]
    permission_mode: str
    max_turns: int
    output_schema: Dict[str, Any]  # JSON schema for structured output
    prompt_hash: str  # Deterministic hash for reproducibility
    prompt_hash_v2: str  # Deterministic hash for full prompt content

    # Extended fields for full schema compliance
    system_append: str = ""
    model: str = "sonnet"
    model_tier: str = "sonnet"
    sandbox_enabled: bool = True
    cwd: str = ""
    station_version: int = 1
    flow_id: str = ""
    flow_version: int = 1
    flow_key: str = ""
    compiled_at: str = ""
    compiler_version: str = COMPILER_VERSION
    handoff_path: str = ""
    required_fields: Tuple[str, ...] = ("status", "summary", "artifacts")
    verification: VerificationRequirements = field(
        default_factory=lambda: VerificationRequirements()
    )
    fragments_used: Tuple[FragmentReference, ...] = ()
    template_id: str = ""
    template_version: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary matching prompt_plan.schema.json."""
        traceability = {
            "station_id": self.station_id,
            "station_version": self.station_version,
            "flow_id": self.flow_id,
            "flow_version": self.flow_version,
            "flow_key": self.flow_key,
            "step_id": self.step_id,
            "prompt_hash": self.prompt_hash,
            "compiled_at": self.compiled_at,
            "compiler_version": self.compiler_version,
        }
        if self.prompt_hash_v2:
            traceability["prompt_hash_v2"] = self.prompt_hash_v2
        if self.template_id:
            traceability["template_id"] = self.template_id
            traceability["template_version"] = self.template_version

        return {
            "system_prompt": {
                "preset": "claude_code",
                "append": self.system_append,
                "combined": self.system_prompt,
                "invariants": [],
                "tone": "neutral",
            },
            "user_prompt": {
                "objective": "",
                "combined": self.user_prompt,
            },
            "output_format": {
                "handoff_path": self.handoff_path,
                "required_fields": list(self.required_fields),
                "schema_ref": "handoff_envelope.schema.json",
            },
            "sdk_options": {
                "model": self.model,
                "model_tier": self.model_tier,
                "permission_mode": self.permission_mode,
                "tools": {
                    "allowed": list(self.allowed_tools),
                },
                "max_turns": self.max_turns,
                "sandbox": {
                    "enabled": self.sandbox_enabled,
                },
                "cwd": self.cwd,
            },
            "traceability": traceability,
            "fragments_used": [
                {"path": f.path, "hash": f.hash, "version": f.version} for f in self.fragments_used
            ],
            "verification": {
                "required_artifacts": list(self.verification.required_artifacts),
                "verification_commands": list(self.verification.verification_commands),
            },
        }
