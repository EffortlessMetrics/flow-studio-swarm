"""Compilation inputs and the public import path for all compiler models.

Keep the annotation names used by the re-exported classes available here
so that get_type_hints() can resolve them through their public module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from types import FunctionType as _FunctionType
from typing import Any, Dict, Iterable, List, Optional, Tuple

from swarm.spec.types import VerificationRequirements as VerificationRequirements

from ._prompt_specs import OutputFormatSpec, SdkOptionsSpec, SystemPromptSpec, UserPromptSpec
from ._references import FragmentReference, TraceabilitySpec, VerificationCommand, VerificationSpec
from ._step_plan import COMPILER_VERSION as COMPILER_VERSION
from ._step_plan import StepPlan


def _preserve_pickle_path(model: type) -> None:
    """Keep class and unbound method names readable by older compilers."""
    origin = model.__module__
    model.__module__ = __name__
    for member in vars(model).values():
        # Leave shared helpers such as dataclasses' __replace__ untouched.
        if isinstance(member, _FunctionType) and member.__module__ == origin:
            member.__module__ = __name__


for _model in (
    SystemPromptSpec,
    UserPromptSpec,
    OutputFormatSpec,
    SdkOptionsSpec,
    TraceabilitySpec,
    FragmentReference,
    VerificationCommand,
    VerificationSpec,
    StepPlan,
):
    _preserve_pickle_path(_model)
del _model


@dataclass
class CompileContext:
    """Context for compilation including run information."""

    run_id: str = ""
    run_base: Path = field(default_factory=lambda: Path("swarm/runs/default"))
    repo_root: Optional[Path] = None
    cwd: Optional[str] = None
    iteration: int = 1
    context_pack: Optional[Any] = None
    scent_trail: str = ""


@dataclass(frozen=True)
class StepIntent:
    """Source-agnostic intent for a single step."""

    flow_id: str
    flow_key: str
    step_id: str
    station_id: str
    objective: str
    scope: Optional[str]
    required_inputs: Tuple[str, ...]
    required_outputs: Tuple[str, ...]
    handoff_path_template: str
    required_fields: Tuple[str, ...]
    sdk_overrides: Dict[str, Any]
    verification_overrides: Dict[str, Any]
    params: Dict[str, Any] = field(default_factory=dict)
    template_id: Optional[str] = None
    template_version: Optional[int] = None
    flow_version: int = 1


@dataclass(frozen=True)
class FlowTemplateVars:
    """Template variables for flow info, with string fallback to flow key."""

    id: str
    key: str
    version: str

    def __str__(self) -> str:
        return self.key


def _dedupe_preserve_order(items: Iterable[str]) -> List[str]:
    """Dedupe items while preserving first-seen order."""
    seen: set = set()
    result: List[str] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result
