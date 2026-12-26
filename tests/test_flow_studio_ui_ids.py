#!/usr/bin/env python3
"""
Tests for Flow Studio UI ID contract.

This test suite validates that:
1. All data-uiid attributes follow the naming pattern
2. No duplicate data-uiid values exist
3. Key UI regions have stable identifiers

The data-uiid pattern is: flow_studio.<region>.<thing>[.subthing][.row:{id}]

Pattern Rules:
- Screen prefix: Always "flow_studio"
- Region: header, sidebar, canvas, inspector, modal, sdlc_bar
- Thing: Specific component name (snake_case)
- Subthing: Optional nested component
- Dynamic IDs: Use ":{id}" suffix for repeated items (e.g., step:build:1, agent:code-implementer)
- No layout-based names: Avoid leftCol, row2, etc.

See CLAUDE.md § UI Contract for full documentation.
"""

import re

import pytest

# The moved tests still need pytest's detailed assertion diagnostics.
pytest.register_assert_rewrite(
    "uiid_automation",
    "uiid_declarations",
    "uiid_static",
    "tests.uiid_automation",
    "tests.uiid_declarations",
    "tests.uiid_static",
)

# Support both pytest's standalone modules and imports through tests.*.
if __package__:
    from . import uiid_automation as automation
    from . import uiid_declarations as declarations
    from . import uiid_helpers as helpers
    from . import uiid_static as static
else:
    import uiid_automation as automation
    import uiid_declarations as declarations
    import uiid_helpers as helpers
    import uiid_static as static

BANNED_PATTERNS = helpers.BANNED_PATTERNS
UIID_PATTERN = helpers.UIID_PATTERN
VALID_REGIONS = helpers.VALID_REGIONS
extract_uiids_from_html = helpers.extract_uiids_from_html
get_flow_studio_html = helpers.get_flow_studio_html
repo_root = helpers.repo_root
validate_uiid = helpers.validate_uiid


def _local_suite(cases: type) -> type:
    """Collect a suite here even when pytest ignores imported test classes.

    Inherit the original methods so fixtures, marks and assertion locations
    still come from the module that defines each test.
    """

    class LocalSuite(cases):
        __doc__ = cases.__doc__

    LocalSuite.__name__ = LocalSuite.__qualname__ = cases.__name__
    return LocalSuite


# Keep the documented selectors and collection order explicit.
TestUIIDPattern = _local_suite(static.TestUIIDPattern)
TestFlowStudioUIIDs = _local_suite(static.TestFlowStudioUIIDs)
TestUIIDConsistency = _local_suite(static.TestUIIDConsistency)
TestUIIDSelectorUsage = _local_suite(automation.TestUIIDSelectorUsage)
TestAccessibilityIDs = _local_suite(automation.TestAccessibilityIDs)
TestUIReadyHandshake = _local_suite(declarations.TestUIReadyHandshake)
TestUIIDIntegrationExample = _local_suite(automation.TestUIIDIntegrationExample)
TestRunHistoryUIIDs = _local_suite(static.TestRunHistoryUIIDs)


class TestRunDetailModalUIIDs:
    """Tests for Run Detail modal data-uiid attributes.

    The Run Detail modal displays detailed information about a selected run.
    These UIIDs enable test automation to:
    - Open and close the modal
    - Read run details
    - Trigger re-run actions

    Playwright selectors:
    - Modal: [data-uiid="flow_studio.modal.run_detail"]
    - Close: [data-uiid="flow_studio.modal.run_detail.close"]
    - Body: [data-uiid="flow_studio.modal.run_detail.body"]
    - Re-run: [data-uiid="flow_studio.modal.run_detail.rerun"]
    """

    def test_run_detail_modal_has_uiid(self):
        """Run detail modal container should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        uiid = "flow_studio.modal.run_detail"
        assert uiid in uiids, (
            f"Run detail modal missing data-uiid='{uiid}'. "
            "This UIID is required for test automation to locate the modal."
        )

    def test_run_detail_close_button_has_uiid(self):
        """Run detail modal close button should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        uiid = "flow_studio.modal.run_detail.close"
        assert uiid in uiids, (
            f"Run detail close button missing data-uiid='{uiid}'. "
            "This UIID is required for test automation to close the modal."
        )

    def test_run_detail_body_has_uiid(self):
        """Run detail modal body should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        uiid = "flow_studio.modal.run_detail.body"
        assert uiid in uiids, (
            f"Run detail body missing data-uiid='{uiid}'. "
            "This UIID is required for test automation to read run details."
        )

    def test_run_detail_rerun_button_has_uiid(self):
        """Run detail modal re-run button should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        uiid = "flow_studio.modal.run_detail.rerun"
        assert uiid in uiids, (
            f"Run detail re-run button missing data-uiid='{uiid}'. "
            "This UIID is required for test automation to trigger re-runs."
        )

    def test_run_detail_modal_elements_have_uiids(self):
        """All key run detail modal elements should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        # Expected run detail modal UIIDs
        expected_modal = [
            "flow_studio.modal.run_detail",
            "flow_studio.modal.run_detail.close",
            "flow_studio.modal.run_detail.body",
            "flow_studio.modal.run_detail.rerun",
        ]

        missing = [e for e in expected_modal if e not in uiids]
        if missing:
            pytest.fail(f"Missing expected run detail modal UIIDs: {', '.join(missing)}")

    def test_run_detail_modal_is_dialog(self):
        """Run detail modal should have proper dialog role for accessibility."""
        html = get_flow_studio_html()

        # Find the run detail modal element
        pattern = re.compile(r'<[^>]*data-uiid="flow_studio\.modal\.run_detail"[^>]*>')
        match = pattern.search(html)
        assert match, "Run detail modal should exist"

        element_html = match.group(0)
        assert 'role="dialog"' in element_html, (
            "Run detail modal should have role='dialog' for accessibility"
        )
        assert 'aria-modal="true"' in element_html, (
            "Run detail modal should have aria-modal='true' for accessibility"
        )


class TestRunDetailModalIntegration:
    """Integration tests demonstrating Run Detail modal selector usage.

    These tests verify that elements exist AND demonstrate the selector
    pattern for actual test automation.
    """

    def test_run_detail_modal_css_selector(self):
        """Verify run detail modal can be reliably located by data-uiid.

        Playwright selector: [data-uiid="flow_studio.modal.run_detail"]
        """
        html = get_flow_studio_html()

        # The recommended CSS selector for test automation
        css_selector = '[data-uiid="flow_studio.modal.run_detail"]'

        # Extract the actual element
        pattern = re.compile(r'<div[^>]*data-uiid="flow_studio\.modal\.run_detail"[^>]*>')
        match = pattern.search(html)
        assert match, f"Element with selector {css_selector} should exist"

        # Verify it's a div element with proper dialog attributes
        element_html = match.group(0)
        assert 'role="dialog"' in element_html, "Run detail modal should be a dialog"

    def test_run_detail_close_is_button(self):
        """Verify run detail close is a button element.

        Playwright selector: [data-uiid="flow_studio.modal.run_detail.close"]
        """
        html = get_flow_studio_html()

        # Extract the close button element
        pattern = re.compile(r'<button[^>]*data-uiid="flow_studio\.modal\.run_detail\.close"[^>]*>')
        match = pattern.search(html)
        assert match, "Run detail close button should exist"

        element_html = match.group(0)
        assert "aria-label=" in element_html, (
            "Close button should have aria-label for accessibility"
        )

    def test_run_detail_rerun_is_button(self):
        """Verify run detail re-run is a button element.

        Playwright selector: [data-uiid="flow_studio.modal.run_detail.rerun"]
        """
        html = get_flow_studio_html()

        # Extract the rerun button element
        pattern = re.compile(r'<button[^>]*data-uiid="flow_studio\.modal\.run_detail\.rerun"[^>]*>')
        match = pattern.search(html)
        assert match, "Run detail rerun button should exist"


TestRunHistoryIntegration = _local_suite(automation.TestRunHistoryIntegration)


class TestDynamicUIIDs:
    """Tests for data-uiid attributes in dynamically rendered components.

    Some components (like run detail modal content, run history items) are
    rendered dynamically by TypeScript. These tests verify the UIIDs are
    present in the compiled JavaScript code.
    """

    def test_backend_badge_uiid_in_run_history(self):
        """Verify backend badge UIID pattern is in run_history.ts.

        The run history module renders backend badges dynamically with:
        data-uiid="flow_studio.sidebar.run_history.item.badge.backend:{run_id}"

        Playwright selector pattern:
        [data-uiid^="flow_studio.sidebar.run_history.item.badge.backend:"]
        """
        js_file = repo_root / "swarm" / "tools" / "flow_studio_ui" / "js" / "run_history.js"
        assert js_file.exists(), "run_history.js should exist"

        content = js_file.read_text(encoding="utf-8")

        # Should contain the backend badge UIID pattern
        assert "flow_studio.sidebar.run_history.item.badge.backend:" in content, (
            "run_history.js should render backend badges with data-uiid"
        )

    def test_events_toggle_uiid_in_run_detail_modal(self):
        """Verify events toggle UIID is in run_detail_modal.ts.

        The run detail modal renders events section dynamically with:
        data-uiid="flow_studio.modal.run_detail.events.toggle"

        Playwright selector:
        [data-uiid="flow_studio.modal.run_detail.events.toggle"]
        """
        js_file = repo_root / "swarm" / "tools" / "flow_studio_ui" / "js" / "run_detail_modal.js"
        assert js_file.exists(), "run_detail_modal.js should exist"

        content = js_file.read_text(encoding="utf-8")

        # Should contain the events toggle UIID
        assert "flow_studio.modal.run_detail.events.toggle" in content, (
            "run_detail_modal.js should render events toggle with data-uiid"
        )

    def test_events_container_uiid_in_run_detail_modal(self):
        """Verify events container UIID is in run_detail_modal.ts.

        The run detail modal renders events section dynamically with:
        data-uiid="flow_studio.modal.run_detail.events.container"

        Playwright selector:
        [data-uiid="flow_studio.modal.run_detail.events.container"]
        """
        js_file = repo_root / "swarm" / "tools" / "flow_studio_ui" / "js" / "run_detail_modal.js"
        assert js_file.exists(), "run_detail_modal.js should exist"

        content = js_file.read_text(encoding="utf-8")

        # Should contain the events container UIID
        assert "flow_studio.modal.run_detail.events.container" in content, (
            "run_detail_modal.js should render events container with data-uiid"
        )

    def test_exemplar_checkbox_uiid_in_run_detail_modal(self):
        """Verify exemplar checkbox UIID is in run_detail_modal.ts.

        The run detail modal renders exemplar checkbox dynamically with:
        data-uiid="flow_studio.modal.run_detail.exemplar"

        Playwright selector:
        [data-uiid="flow_studio.modal.run_detail.exemplar"]
        """
        js_file = repo_root / "swarm" / "tools" / "flow_studio_ui" / "js" / "run_detail_modal.js"
        assert js_file.exists(), "run_detail_modal.js should exist"

        content = js_file.read_text(encoding="utf-8")

        # Should contain the exemplar checkbox UIID
        assert "flow_studio.modal.run_detail.exemplar" in content, (
            "run_detail_modal.js should render exemplar checkbox with data-uiid"
        )


TestBackendBadgeUIIDs = _local_suite(declarations.TestBackendBadgeUIIDs)
TestEventsTimelineUIIDs = _local_suite(declarations.TestEventsTimelineUIIDs)
