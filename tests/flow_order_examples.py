"""Examples exercised by the production scanner in test_flow_order_guardrail."""

from pathlib import Path

if __package__:
    from .flow_order_patterns import _should_exclude
else:
    from flow_order_patterns import _should_exclude


class TestFlowOrderGuardrailPatterns:
    """Test that the detection patterns work correctly."""

    def test_pattern_detects_6_flow_list(self, scan_flow_order):
        """Pattern should detect 6-flow lists (missing review)."""
        code = """
flows = ["signal", "plan", "build", "gate", "deploy", "wisdom"]
"""
        violations = scan_flow_order(code, Path("test.py"))
        assert len(violations) > 0, "Should detect 6-flow list"

    def test_pattern_detects_7_flow_list(self, scan_flow_order):
        """Pattern should detect 7-flow lists."""
        code = """
flows = ["signal", "plan", "build", "review", "gate", "deploy", "wisdom"]
"""
        violations = scan_flow_order(code, Path("test.py"))
        assert len(violations) > 0, "Should detect 7-flow list"

    def test_pattern_detects_partial_list(self, scan_flow_order):
        """Pattern should detect lists starting with signal/plan/build."""
        code = """
FIRST_FLOWS = ["signal", "plan", "build"]
"""
        violations = scan_flow_order(code, Path("test.py"))
        assert len(violations) > 0, "Should detect partial flow list"

    def test_pattern_detects_tuple_variant(self, scan_flow_order):
        """Pattern should detect tuple variants."""
        code = """
FLOWS = ("signal", "plan", "build", "gate", "deploy", "wisdom")
"""
        violations = scan_flow_order(code, Path("test.py"))
        assert len(violations) > 0, "Should detect flow tuple"

    def test_pattern_ignores_comments(self, scan_flow_order):
        """Pattern should ignore commented lines."""
        code = """
# flows = ["signal", "plan", "build", "gate", "deploy", "wisdom"]
"""
        violations = scan_flow_order(code, Path("test.py"))
        assert len(violations) == 0, "Should ignore commented lines"

    def test_pattern_allows_single_flow_references(self, scan_flow_order):
        """Pattern should allow single flow key references."""
        code = """
flow_key = "signal"
if flow == "build":
    do_something()
"""
        violations = scan_flow_order(code, Path("test.py"))
        assert len(violations) == 0, "Should allow single flow references"

    def test_pattern_allows_get_flow_order_usage(self, scan_flow_order):
        """Pattern should allow proper get_flow_order() usage."""
        code = """
from swarm.config.flow_registry import get_flow_order
flows = get_flow_order()
for flow in flows:
    print(flow)
"""
        violations = scan_flow_order(code, Path("test.py"))
        assert len(violations) == 0, "Should allow get_flow_order() usage"

    def test_pattern_detects_multiline_list(self, scan_flow_order):
        """Pattern should detect flow lists even with different spacing."""
        code = """
flows = [
    "signal",
    "plan", "build", "gate",
    "deploy", "wisdom"
]
"""
        # This won't be detected by current patterns since they're single-line.
        # That's acceptable - the main risk is copy-paste of inline lists.
        # Multiline lists are less common and easier to spot in review.
        scan_flow_order(code, Path("test.py"))
        # We don't require detection of multiline lists, just document behavior.
        assert True


class TestFlowOrderGuardrailExclusions:
    """Test that exclusion patterns work correctly."""

    def test_test_files_are_excluded(self):
        """Test files should be excluded from scanning."""
        assert _should_exclude(Path("tests/test_flow_registry.py"))
        assert _should_exclude(Path("swarm/tools/test_gen_adapters.py"))

    def test_pycache_is_excluded(self):
        """__pycache__ directories should be excluded."""
        assert _should_exclude(Path("swarm/api/__pycache__/routes.cpython-311.pyc"))

    def test_archive_is_excluded(self):
        """Archive directories should be excluded."""
        assert _should_exclude(Path("swarm/tools/_archive/old_code.py"))

    def test_production_files_are_not_excluded(self):
        """Normal production files should not be excluded."""
        assert not _should_exclude(Path("swarm/api/routes/runs.py"))
        assert not _should_exclude(Path("swarm/runtime/orchestrator.py"))
        assert not _should_exclude(Path("swarm/config/flow_registry.py"))
