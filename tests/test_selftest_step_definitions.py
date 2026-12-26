"""The step registry is data. Exercise both import contexts without running a step."""

import json
import runpy
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace
from typing import get_type_hints

from swarm.tools import selftest_config as config


def test_every_definition_is_wired_once():
    from swarm.tools.selftest_step_definitions import step_definitions

    definitions = step_definitions(
        config.SelfTestTier, config.SelfTestSeverity, config.SelfTestCategory
    )
    steps = config.get_steps_in_order()
    assert steps is config.SELFTEST_STEPS
    assert len(steps) == len(definitions)
    assert {step.id for step in steps} == set(definitions)
    for step in steps:
        assert config.get_step_by_id(step.id) is step
        for field, value in definitions[step.id].items():
            assert getattr(step, field) == value
        assert step.command is not definitions[step.id]["command"]


def test_registry_order_is_distinct_from_wave_order():
    steps = config.get_steps_in_order(until_id="provider-env-check")
    assert [step.id for step in steps[-3:]] == [
        "runs-gc-dry-check",
        "ac-coverage",
        "provider-env-check",
    ]
    assert [config.get_wave_for_step(step.id) for step in steps[-3:]] == [1, 4, 1]
    assert config.get_steps_in_order("provider-env-check", config.SelfTestTier.OPTIONAL) == [
        config.get_step_by_id("ac-coverage")
    ]


def test_step_metadata_survives_assembly():
    step = config.get_step_by_id("devex-contract")
    assert step.dependencies == ["core-checks"]
    assert step.ac_ids == [
        "AC-SELFTEST-INTROSPECTABLE",
        "AC-SELFTEST-FAILURE-HINTS",
        "AC-SELFTEST-DEGRADATION-TRACKED",
    ]
    assert step.timeout == 300
    assert step.allow_fail_in_degraded
    assert len(step.command) == 3
    assert step.full_command() == " && ".join(step.command)
    assert config.get_step_by_id("flowstudio-smoke").timeout == 15
    assert config.get_step_by_id("provider-env-check").timeout == 30
    assert "timeout" not in step.to_dict()
    assert json.loads(config.to_json([step])) == [step.to_dict()]


def test_config_loads_its_own_definitions_by_path(monkeypatch):
    # A top-level import from a different checkout may already be cached.
    path = Path(config.__file__)
    search_path = sys.path.copy()
    other = SimpleNamespace(step_definitions=lambda *_: {})
    monkeypatch.setitem(sys.modules, "selftest_step_definitions", other)
    loaded = runpy.run_path(str(path))
    assert sys.path == search_path
    assert sys.modules["selftest_step_definitions"] is other
    assert loaded["to_json"]() == config.to_json()
    assert loaded["EXECUTION_WAVES"] == config.EXECUTION_WAVES
    assert loaded["SelfTestStep"] is not config.SelfTestStep
    assert get_type_hints(loaded["SelfTestStep"])["tier"] is loaded["SelfTestTier"]
    for actual, expected in zip(loaded["SELFTEST_STEPS"], config.SELFTEST_STEPS, strict=True):
        assert type(actual) is loaded["SelfTestStep"]
        assert type(actual.tier) is loaded["SelfTestTier"]
        assert type(actual.severity) is loaded["SelfTestSeverity"]
        assert type(actual.category) is loaded["SelfTestCategory"]
        assert actual.timeout == expected.timeout
        assert actual.command is not expected.command


def test_file_loader_can_assign_a_dotted_alias():
    spec = spec_from_file_location("plan_audit.config", config.__file__)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.SelfTestStep.__module__ == "plan_audit.config"
    assert module.to_json() == config.to_json()
    assert all(type(step) is module.SelfTestStep for step in module.SELFTEST_STEPS)
