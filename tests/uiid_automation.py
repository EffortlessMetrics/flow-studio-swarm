"""Selector examples and accessibility contracts for Flow Studio automation."""

import re

import pytest

if __package__:
    from .uiid_helpers import extract_uiids_from_html, get_flow_studio_html
else:
    from uiid_helpers import extract_uiids_from_html, get_flow_studio_html


class TestUIIDSelectorUsage:
    """Tests demonstrating how to locate elements using data-uiid selectors.

    These tests serve as examples for Playwright/test automation scripts.
    Instead of using brittle CSS selectors like '#run-selector' or
    '.mode-toggle button:first-child', use data-uiid attributes for stable selectors.

    Example Playwright usage:
        # Instead of: page.locator('#run-selector')
        # Use: page.locator('[data-uiid="flow_studio.sidebar.run_selector.select"]')

        # Instead of: page.locator('.search-input')
        # Use: page.locator('[data-uiid="flow_studio.header.search.input"]')
    """

    def test_locate_search_input_by_uiid(self):
        """Demonstrate locating search input by data-uiid."""
        html = get_flow_studio_html()

        # This is the recommended way to locate the search input
        uiid = "flow_studio.header.search.input"
        pattern = f'data-uiid="{uiid}"'

        assert pattern in html, f"Search input with data-uiid={uiid} should exist"

        # Also verify it has expected attributes
        assert 'id="search-input"' in html, "Search input should have id for backwards compat"

    def test_locate_run_selector_by_uiid(self):
        """Demonstrate locating run selector by data-uiid."""
        html = get_flow_studio_html()

        # This is the recommended way to locate the run selector
        uiid = "flow_studio.sidebar.run_selector.select"
        pattern = f'data-uiid="{uiid}"'

        assert pattern in html, f"Run selector with data-uiid={uiid} should exist"

    def test_locate_flow_list_by_uiid(self):
        """Demonstrate locating flow list by data-uiid."""
        html = get_flow_studio_html()

        # This is the recommended way to locate the flow list
        uiid = "flow_studio.sidebar.flow_list"
        pattern = f'data-uiid="{uiid}"'

        assert pattern in html, f"Flow list with data-uiid={uiid} should exist"

    def test_uiid_selectors_are_unique(self):
        """Verify each data-uiid can uniquely identify an element.

        This is critical for test automation - selectors must be unique.
        """
        html = get_flow_studio_html()
        uiids = extract_uiids_from_html(html)

        # Group by UIID value
        from collections import Counter

        uiid_counts = Counter(uiid for uiid, _ in uiids)

        # Each UIID should appear exactly once
        duplicates = [(uiid, count) for uiid, count in uiid_counts.items() if count > 1]

        assert not duplicates, f"UIIDs must be unique for reliable selectors: {duplicates}"


class TestAccessibilityIDs:
    """Tests for accessibility-related ID attributes."""

    def test_aria_labelledby_references_exist(self):
        """aria-labelledby references should point to existing IDs."""
        html = get_flow_studio_html()

        # Find all aria-labelledby references
        labelledby_pattern = re.compile(r'aria-labelledby="([^"]+)"')
        matches = labelledby_pattern.findall(html)

        # Find all IDs in the document
        id_pattern = re.compile(r'\bid="([^"]+)"')
        all_ids = set(id_pattern.findall(html))

        missing = []
        for ref in matches:
            # aria-labelledby can have multiple space-separated IDs
            for id_ref in ref.split():
                if id_ref not in all_ids:
                    missing.append(id_ref)

        if missing:
            pytest.fail(f"aria-labelledby references non-existent IDs: {', '.join(missing)}")

    def test_aria_controls_references_exist(self):
        """aria-controls references should point to existing IDs."""
        html = get_flow_studio_html()

        # Find all aria-controls references
        controls_pattern = re.compile(r'aria-controls="([^"]+)"')
        matches = controls_pattern.findall(html)

        # Find all IDs in the document
        id_pattern = re.compile(r'\bid="([^"]+)"')
        all_ids = set(id_pattern.findall(html))

        missing = []
        for ref in matches:
            for id_ref in ref.split():
                if id_ref not in all_ids:
                    missing.append(id_ref)

        if missing:
            pytest.fail(f"aria-controls references non-existent IDs: {', '.join(missing)}")


class TestUIIDIntegrationExample:
    """Integration test examples showing real data-uiid usage.

    These tests verify that elements exist AND demonstrate the selector
    pattern for actual test automation. Unlike TestUIIDSelectorUsage which
    just checks if patterns exist in HTML, these tests extract the actual
    element attributes to show how to build working selectors.
    """

    def test_search_input_selector_integration(self):
        """Verify search input can be reliably located by data-uiid.

        Playwright selector: [data-uiid="flow_studio.header.search.input"]
        """
        html = get_flow_studio_html()

        # Build the actual CSS selector pattern
        selector = '[data-uiid="flow_studio.header.search.input"]'

        # Verify the element exists with this selector
        assert selector.replace('[data-uiid="', 'data-uiid="').replace('"]', '"') in html

        # Extract the element's id for backwards-compatibility check
        pattern = re.compile(r'<input[^>]*data-uiid="flow_studio\.header\.search\.input"[^>]*>')
        match = pattern.search(html)
        assert match, "Search input element should exist with data-uiid"

        element_html = match.group(0)
        assert 'id="search-input"' in element_html, (
            "Search input should have legacy id for backwards compatibility"
        )

    def test_run_selector_css_selector(self):
        """Verify run selector dropdown can be reliably located by data-uiid.

        Playwright selector: [data-uiid="flow_studio.sidebar.run_selector.select"]
        """
        html = get_flow_studio_html()

        # The recommended CSS selector for test automation
        css_selector = '[data-uiid="flow_studio.sidebar.run_selector.select"]'

        # Extract the actual <select> element
        pattern = re.compile(
            r'<select[^>]*data-uiid="flow_studio\.sidebar\.run_selector\.select"[^>]*>'
        )
        match = pattern.search(html)
        assert match, f"Element with selector {css_selector} should exist"

        # Verify it's a <select> element (important for automation)
        element_html = match.group(0)
        assert element_html.startswith("<select"), "Run selector should be a <select> element"

    def test_mode_toggle_buttons_by_uiid(self):
        """Verify mode toggle buttons can be located by data-uiid.

        Playwright selectors:
        - [data-uiid="flow_studio.header.mode.author"]
        - [data-uiid="flow_studio.header.mode.operator"]
        """
        html = get_flow_studio_html()

        # Both mode buttons should exist
        for mode in ["author", "operator"]:
            uiid = f"flow_studio.header.mode.{mode}"
            css_selector = f'[data-uiid="{uiid}"]'

            # Verify the pattern exists
            assert f'data-uiid="{uiid}"' in html, (
                f"Mode button with selector {css_selector} should exist"
            )

    def test_legend_toggle_has_aria_expanded(self):
        """Verify legend toggle has aria-expanded for state tracking.

        This validates that clicking the legend toggle will update aria-expanded,
        which tests can use to verify toggle state without visual inspection.

        Playwright example:
            toggle = page.locator('[data-uiid="flow_studio.canvas.legend.toggle"]')
            await expect(toggle).to_have_attribute('aria-expanded', 'true')
        """
        html = get_flow_studio_html()

        # Find the legend toggle element
        pattern = re.compile(r'<[^>]*data-uiid="flow_studio\.canvas\.legend\.toggle"[^>]*>')
        match = pattern.search(html)
        assert match, "Legend toggle should exist"

        element_html = match.group(0)
        assert "aria-expanded=" in element_html, "Legend toggle should have aria-expanded attribute"


class TestRunHistoryIntegration:
    """Integration tests demonstrating Run History selector usage.

    These tests verify that elements exist AND demonstrate the selector
    pattern for actual test automation.
    """

    def test_run_history_list_has_role(self):
        """Verify run history list has proper list role for accessibility.

        Playwright selector: [data-uiid="flow_studio.sidebar.run_history.list"]
        """
        html = get_flow_studio_html()

        # Extract the run history list element
        pattern = re.compile(r'<div[^>]*data-uiid="flow_studio\.sidebar\.run_history\.list"[^>]*>')
        match = pattern.search(html)
        assert match, "Run history list should exist"

        element_html = match.group(0)
        assert 'role="list"' in element_html, (
            "Run history list should have role='list' for accessibility"
        )

    def test_run_history_list_has_aria_label(self):
        """Verify run history list has aria-label for accessibility."""
        html = get_flow_studio_html()

        # Extract the run history list element
        pattern = re.compile(r'<div[^>]*data-uiid="flow_studio\.sidebar\.run_history\.list"[^>]*>')
        match = pattern.search(html)
        assert match, "Run history list should exist"

        element_html = match.group(0)
        assert "aria-label=" in element_html, (
            "Run history list should have aria-label for accessibility"
        )
