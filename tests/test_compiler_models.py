"""Compatibility of the public compiler models and serialized step plans."""

import pickle
import pickletools
from typing import Tuple, get_type_hints

import pytest
from swarm.spec import compiler
from swarm.spec.compiler import models
from swarm.spec.types import VerificationRequirements


@pytest.mark.parametrize(
    "name",
    [
        "SystemPromptSpec",
        "UserPromptSpec",
        "OutputFormatSpec",
        "SdkOptionsSpec",
        "TraceabilitySpec",
        "FragmentReference",
        "VerificationCommand",
        "VerificationSpec",
        "StepPlan",
        "CompileContext",
        "StepIntent",
        "FlowTemplateVars",
    ],
)
def test_model_keeps_public_import_and_pickle_path(name):
    model = getattr(models, name)
    assert getattr(compiler, name) is model
    # Protocol 0 exposes the global name an older installation must resolve.
    operations = pickletools.genops(pickle.dumps(model, protocol=0))
    assert [arg for op, arg, _ in operations if op.name == "GLOBAL"] == [
        f"swarm.spec.compiler.models {name}"
    ]


def test_nested_annotations_resolve_through_public_models():
    hints = get_type_hints(models.StepPlan)
    assert hints["verification"] is VerificationRequirements
    assert hints["fragments_used"] == Tuple[models.FragmentReference, ...]
    assert (
        get_type_hints(models.VerificationSpec)["verification_commands"]
        == Tuple[models.VerificationCommand, ...]
    )


def test_compiled_plan_preserves_fragment_order_and_serializer_identity():
    fragments = (
        models.FragmentReference("second.md", "abc", "2"),
        models.FragmentReference("first.md", "", "1"),
    )
    plan = models.StepPlan(
        step_id="implement",
        station_id="code-implementer",
        system_prompt="system",
        user_prompt="user",
        allowed_tools=("Read",),
        permission_mode="plan",
        max_turns=2,
        output_schema={},
        prompt_hash="short",
        prompt_hash_v2="full",
        fragments_used=fragments,
    )

    serialize = models.StepPlan.to_dict
    assert serialize.__module__ == "swarm.spec.compiler.models"
    assert models.StepPlan.__init__.__module__ == serialize.__module__
    assert plan.verification == VerificationRequirements()
    assert plan.compiler_version == compiler.COMPILER_VERSION
    document = serialize(plan)
    assert document["traceability"]["prompt_hash_v2"] == "full"
    assert "template_id" not in document["traceability"]
    assert document["fragments_used"] == [
        {"path": "second.md", "hash": "abc", "version": "2"},
        {"path": "first.md", "hash": "", "version": "1"},
    ]
