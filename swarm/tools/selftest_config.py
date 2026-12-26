#!/usr/bin/env python3
"""
selftest_config.py - Selftest configuration and data model

Defines the structure and registry of selftest steps. The selftest system is
**composable, layered, and introspectable**:

- **Composable**: Steps are independent; can run individually or in sequence
- **Layered**: KERNEL (must work) vs GOVERNANCE (nice-to-have) vs OPTIONAL
- **Introspectable**: Clear status, dependencies, and failure modes

## SelfTestTier

- KERNEL: Must pass; failures block workflow (critical checks)
- GOVERNANCE: Should pass; failures are warnings in degraded mode
- OPTIONAL: Nice-to-have; failures are informational

## SelfTestStep

Represents one selftest step with:
- id: unique identifier (e.g., 'core-checks')
- description: human-readable description
- tier: SelfTestTier (KERNEL, GOVERNANCE, OPTIONAL)
- command: shell command(s) to run (list of strings, joined with &&)
- allow_fail_in_degraded: bool (if True, failures are warnings in --degraded mode)
- dependencies: list of step ids that must pass before this step runs

## Step Registry

16 steps in order:
1. core-checks           (tier: KERNEL)      Python ruff linting + compile checks
2. skills-governance    (tier: GOVERNANCE)  skills-lint, skills-fmt
3. agents-governance    (tier: GOVERNANCE)  agents-lint, agents-fmt
4. bdd                  (tier: GOVERNANCE)  cucumber features
5. ac-status            (tier: GOVERNANCE)  validate AC coverage
6. policy-tests         (tier: GOVERNANCE)  OPA/Conftest
7. devex-contract       (tier: GOVERNANCE)  flows, xtask commands, skills
8. graph-invariants     (tier: GOVERNANCE)  governance graph connectivity
9. flowstudio-smoke     (tier: GOVERNANCE)  Flow Studio API health check
10. gemini-stepwise-tests (tier: GOVERNANCE)  Unit tests for GeminiStepwiseBackend
11. claude-stepwise-tests (tier: GOVERNANCE)  Unit tests for ClaudeStepwiseBackend
12. runs-gc-dry-check    (tier: GOVERNANCE)  Runs garbage collection health check
13. provider-env-check   (tier: GOVERNANCE)  Provider environment variable validation
14. wisdom-smoke         (tier: GOVERNANCE)  Wisdom summarizer and aggregator validation
15. ac-coverage          (tier: OPTIONAL)    coverage thresholds
16. extras              (tier: OPTIONAL)    experimental checks
"""

import json
import sys as _sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path as _Path
from typing import List, Optional

# A file loader can give this module an arbitrary name, even when a different
# checkout is already imported. Resolve definitions from this file's directory.
_tools_dir = _Path(__file__).parent
if str(_tools_dir) in getattr(_sys.modules.get(__package__), "__path__", ()):
    from .selftest_step_definitions import step_definitions as _step_definitions
else:
    from importlib import util as _import_util

    _spec = _import_util.spec_from_file_location(
        "selftest_step_definitions", _tools_dir / "selftest_step_definitions.py"
    )
    if _spec is None or _spec.loader is None:
        raise ImportError(f"Cannot load selftest step definitions from {_tools_dir}")
    _definitions = _import_util.module_from_spec(_spec)
    _spec.loader.exec_module(_definitions)
    _step_definitions = _definitions.step_definitions


class SelfTestTier(Enum):
    """Selftest tier indicating criticality and failure behavior."""

    KERNEL = "kernel"  # Must pass; failures block workflow
    GOVERNANCE = "governance"  # Should pass; can warn in degraded mode
    OPTIONAL = "optional"  # Nice-to-have; failures are informational


class SelfTestSeverity(Enum):
    """Severity level of a selftest step."""

    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class SelfTestCategory(Enum):
    """Category of a selftest step."""

    SECURITY = "security"
    PERFORMANCE = "performance"
    CORRECTNESS = "correctness"
    GOVERNANCE = "governance"


@dataclass
class SelfTestStep:
    """
    Represents one selftest step.

    Attributes:
        id: Unique identifier (e.g., 'core-checks')
        name: Human-readable name (e.g., 'Core Checks')
        description: Human-readable description
        tier: SelfTestTier (KERNEL, GOVERNANCE, OPTIONAL)
        severity: SelfTestSeverity (CRITICAL, WARNING, INFO)
        category: SelfTestCategory (SECURITY, PERFORMANCE, CORRECTNESS, GOVERNANCE)
        command: List of shell commands to run in sequence (joined with &&)
        allow_fail_in_degraded: If True, failures become warnings in --degraded mode
        dependencies: List of step ids that must pass before this step runs
        ac_ids: List of acceptance criteria IDs that this step covers (e.g., ['AC-SELFTEST-KERNEL-FAST'])
        timeout: Timeout in seconds for step execution (default: 300)
    """

    id: str
    name: str
    description: str
    tier: SelfTestTier
    severity: SelfTestSeverity
    category: SelfTestCategory
    command: List[str]
    ac_ids: List[str] = None
    allow_fail_in_degraded: bool = False
    dependencies: Optional[List[str]] = None
    timeout: int = 300  # Default 5 minute timeout

    def __post_init__(self):
        """Validate step definition."""
        if not self.id or not self.name or not self.description:
            raise ValueError("id, name, and description are required")
        if not self.command or not isinstance(self.command, list):
            raise ValueError("command must be a non-empty list of strings")
        if not all(isinstance(c, str) for c in self.command):
            raise ValueError("all commands must be strings")
        if not isinstance(self.severity, SelfTestSeverity):
            raise ValueError("severity must be SelfTestSeverity enum")
        if not isinstance(self.category, SelfTestCategory):
            raise ValueError("category must be SelfTestCategory enum")
        if self.timeout <= 0:
            raise ValueError(f"timeout for step {self.id!r} must be > 0")
        if self.dependencies is None:
            self.dependencies = []
        if self.ac_ids is None:
            self.ac_ids = []

    def full_command(self) -> str:
        """Return the full command as a single string (commands joined with &&)."""
        return " && ".join(self.command)

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "tier": self.tier.value,
            "severity": self.severity.value,
            "category": self.category.value,
            "command": self.command,
            "ac_ids": self.ac_ids or [],
            "allow_fail_in_degraded": self.allow_fail_in_degraded,
            "dependencies": self.dependencies or [],
        }


def _build_steps() -> List[SelfTestStep]:
    definitions = _step_definitions(SelfTestTier, SelfTestSeverity, SelfTestCategory)

    def step(
        step_id: str, *, ac_ids: List[str], dependencies: Optional[List[str]] = None
    ) -> SelfTestStep:
        return SelfTestStep(
            id=step_id, ac_ids=ac_ids, dependencies=dependencies, **definitions[step_id]
        )

    # The AC freshness check reads these assignments directly from this file.
    # Keep registry order, coverage and dependency edges together.
    return [
        step(
            "core-checks",
            ac_ids=["AC-SELFTEST-KERNEL-FAST", "AC-SELFTEST-FAILURE-HINTS"],
        ),
        step(
            "skills-governance",
            ac_ids=[
                "AC-SELFTEST-INTROSPECTABLE",
                "AC-SELFTEST-FAILURE-HINTS",
                "AC-SELFTEST-DEGRADATION-TRACKED",
            ],
        ),
        step(
            "agents-governance",
            ac_ids=[
                "AC-SELFTEST-INTROSPECTABLE",
                "AC-SELFTEST-FAILURE-HINTS",
                "AC-SELFTEST-DEGRADATION-TRACKED",
            ],
        ),
        step(
            "bdd",
            ac_ids=[
                "AC-SELFTEST-INTROSPECTABLE",
                "AC-SELFTEST-FAILURE-HINTS",
                "AC-SELFTEST-DEGRADATION-TRACKED",
            ],
        ),
        step(
            "ac-status",
            ac_ids=[
                "AC-SELFTEST-INTROSPECTABLE",
                "AC-SELFTEST-FAILURE-HINTS",
                "AC-SELFTEST-DEGRADATION-TRACKED",
            ],
        ),
        step(
            "policy-tests",
            ac_ids=[
                "AC-SELFTEST-INTROSPECTABLE",
                "AC-SELFTEST-FAILURE-HINTS",
                "AC-SELFTEST-DEGRADATION-TRACKED",
            ],
        ),
        step(
            "devex-contract",
            ac_ids=[
                "AC-SELFTEST-INTROSPECTABLE",
                "AC-SELFTEST-FAILURE-HINTS",
                "AC-SELFTEST-DEGRADATION-TRACKED",
            ],
            dependencies=["core-checks"],
        ),
        step(
            "graph-invariants",
            ac_ids=[
                "AC-SELFTEST-INTROSPECTABLE",
                "AC-SELFTEST-FAILURE-HINTS",
                "AC-SELFTEST-DEGRADATION-TRACKED",
            ],
            dependencies=["devex-contract"],
        ),
        step(
            "flowstudio-smoke",
            ac_ids=[
                "AC-SELFTEST-INTROSPECTABLE",
                "AC-SELFTEST-FAILURE-HINTS",
                "AC-SELFTEST-DEGRADATION-TRACKED",
            ],
        ),
        step(
            "gemini-stepwise-tests",
            ac_ids=["AC-SELFTEST-STEPWISE-GEMINI"],
        ),
        step(
            "claude-stepwise-tests",
            ac_ids=["AC-SELFTEST-STEPWISE-CLAUDE"],
        ),
        step(
            "runs-gc-dry-check",
            ac_ids=["AC-SELFTEST-RUNS-GC-HEALTH"],
            dependencies=["core-checks"],
        ),
        step(
            "ac-coverage",
            ac_ids=["AC-SELFTEST-INDIVIDUAL-STEPS", "AC-SELFTEST-FAILURE-HINTS"],
        ),
        step(
            "provider-env-check",
            ac_ids=["AC-SELFTEST-PROVIDER-ENV"],
        ),
        step(
            "wisdom-smoke",
            ac_ids=["AC-SELFTEST-WISDOM-SMOKE"],
        ),
        step(
            "extras",
            ac_ids=["AC-SELFTEST-DEGRADED", "AC-SELFTEST-FAILURE-HINTS"],
        ),
    ]


SELFTEST_STEPS = _build_steps()


# Wave-based parallelization (steps in same wave can run in parallel)
# Based on dependency analysis from DISTRIBUTED_SELFTEST_DESIGN.md
EXECUTION_WAVES = [
    # Wave 0: Kernel (must run first, sequential - blocking)
    ["core-checks"],
    # Wave 1: Independent GOVERNANCE steps (parallel after kernel)
    [
        "skills-governance",
        "agents-governance",
        "bdd",
        "ac-status",
        "policy-tests",
        "flowstudio-smoke",
        "gemini-stepwise-tests",
        "claude-stepwise-tests",
        "runs-gc-dry-check",
        "provider-env-check",
        "wisdom-smoke",
    ],
    # Wave 2: devex-contract (depends on core-checks, already satisfied)
    ["devex-contract"],
    # Wave 3: graph-invariants (depends on devex-contract)
    ["graph-invariants"],
    # Wave 4: Optional (depends on all GOVERNANCE)
    ["ac-coverage", "extras"],
]


def get_wave_for_step(step_id: str) -> Optional[int]:
    """Get the wave index for a given step id."""
    for wave_idx, wave_steps in enumerate(EXECUTION_WAVES):
        if step_id in wave_steps:
            return wave_idx
    return None


def validate_wave_definitions() -> List[str]:
    """
    Validate that wave definitions are consistent with step registry.

    Returns:
        List of error messages (empty if valid).
    """
    errors = []
    step_ids = {step.id for step in SELFTEST_STEPS}

    # Check all wave steps exist in registry
    wave_steps_seen = set()
    for wave_idx, wave_steps in enumerate(EXECUTION_WAVES):
        for step_id in wave_steps:
            if step_id not in step_ids:
                errors.append(f"Wave {wave_idx} references unknown step '{step_id}'")
            if step_id in wave_steps_seen:
                errors.append(f"Step '{step_id}' appears in multiple waves")
            wave_steps_seen.add(step_id)

    # Check all registry steps are in some wave
    for step in SELFTEST_STEPS:
        if step.id not in wave_steps_seen:
            errors.append(f"Step '{step.id}' is not assigned to any wave")

    # Check dependency constraints are respected
    for step in SELFTEST_STEPS:
        if step.dependencies:
            step_wave = get_wave_for_step(step.id)
            if step_wave is None:
                continue
            for dep_id in step.dependencies:
                dep_wave = get_wave_for_step(dep_id)
                if dep_wave is None:
                    continue
                if dep_wave >= step_wave:
                    errors.append(
                        f"Step '{step.id}' (wave {step_wave}) depends on "
                        f"'{dep_id}' (wave {dep_wave}) which runs at same "
                        f"time or later"
                    )

    return errors


def get_step_by_id(step_id: str) -> Optional[SelfTestStep]:
    """Retrieve a step by its id."""
    for step in SELFTEST_STEPS:
        if step.id == step_id:
            return step
    return None


def validate_step_list() -> List[str]:
    """
    Validate the step list for consistency.

    Returns:
        List of error messages (empty if valid).
    """
    errors = []
    step_ids = {step.id for step in SELFTEST_STEPS}

    # Check for duplicate ids
    seen = set()
    for step in SELFTEST_STEPS:
        if step.id in seen:
            errors.append(f"Duplicate step id: {step.id}")
        seen.add(step.id)

    # Check for invalid dependencies
    for step in SELFTEST_STEPS:
        if step.dependencies:
            for dep_id in step.dependencies:
                if dep_id not in step_ids:
                    errors.append(f"Step '{step.id}' has invalid dependency '{dep_id}'")

    # Check for circular dependencies
    def has_circular_dependency(step_id: str, visited: set) -> bool:
        if step_id in visited:
            return True
        visited.add(step_id)
        step = get_step_by_id(step_id)
        if step and step.dependencies:
            for dep_id in step.dependencies:
                if has_circular_dependency(dep_id, visited.copy()):
                    return True
        return False

    for step in SELFTEST_STEPS:
        if has_circular_dependency(step.id, set()):
            errors.append(f"Step '{step.id}' has circular dependencies")

    return errors


def get_steps_in_order(
    until_id: Optional[str] = None, filter_tier: Optional[SelfTestTier] = None
) -> List[SelfTestStep]:
    """
    Get steps in execution order, optionally filtered by tier or up to a specific step.

    Args:
        until_id: If specified, only include steps up to and including this step id
        filter_tier: If specified, only include steps of this tier

    Returns:
        List of steps in order
    """
    steps = SELFTEST_STEPS
    if until_id:
        idx = None
        for i, step in enumerate(steps):
            if step.id == until_id:
                idx = i
                break
        if idx is not None:
            steps = steps[: idx + 1]
        else:
            raise ValueError(f"Unknown step id: {until_id}")

    if filter_tier:
        steps = [step for step in steps if step.tier == filter_tier]

    return steps


def to_json(steps: Optional[List[SelfTestStep]] = None) -> str:
    """Convert step list to JSON."""
    if steps is None:
        steps = SELFTEST_STEPS
    return json.dumps([step.to_dict() for step in steps], indent=2)
