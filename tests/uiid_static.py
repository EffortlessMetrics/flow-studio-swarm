"""Validate the naming rules and selectors present in the static HTML shell."""

import re

import pytest

if __package__:
    from .uiid_helpers import extract_uiids_from_html, get_flow_studio_html, validate_uiid
else:
    from uiid_helpers import extract_uiids_from_html, get_flow_studio_html, validate_uiid


class TestUIIDPattern:
    """Tests for data-uiid pattern validation."""

    def test_valid_patterns(self):
        """Verify valid patterns are accepted."""
        valid_examples = [
            "flow_studio",  # Root container
            "flow_studio.header",
            "flow_studio.header.search",
            "flow_studio.header.search.input",
            "flow_studio.sidebar.flow_list",
            "flow_studio.canvas.outline",
            "flow_studio.canvas.outline.step:build:1",
            "flow_studio.inspector.properties",
            "flow_studio.modal.selftest",
            "flow_studio.modal.selftest.close",
            "flow_studio.sdlc_bar.flows",
        ]

        for uiid in valid_examples:
            errors = validate_uiid(uiid)
            assert not errors, f"Valid pattern '{uiid}' was rejected: {errors}"

    def test_invalid_patterns_rejected(self):
        """Verify invalid patterns are rejected."""
        invalid_examples = [
            ("header.search", "missing flow_studio prefix"),
            ("FlowStudio.header", "wrong prefix case"),
            ("flow_studio.Header", "uppercase region"),
            ("flow_studio.header.Search", "uppercase component"),
            ("other_app.header", "wrong app prefix"),
        ]

        for uiid, reason in invalid_examples:
            errors = validate_uiid(uiid)
            assert errors, f"Invalid pattern '{uiid}' ({reason}) should be rejected"

    def test_banned_layout_names_rejected(self):
        """Verify layout-based names are rejected."""
        banned_examples = [
            ("flow_studio.header.leftcol", "leftCol"),
            ("flow_studio.header.row2", "row<N>"),
            ("flow_studio.sidebar.column1", "column<N>"),
        ]

        for uiid, expected_pattern in banned_examples:
            errors = validate_uiid(uiid)
            assert any("banned" in e.lower() for e in errors), (
                f"Banned pattern '{uiid}' should be rejected (expected pattern: {expected_pattern})"
            )


class TestFlowStudioUIIDs:
    """Tests for Flow Studio HTML data-uiid attributes."""

    def test_uiids_follow_pattern(self):
        """All data-uiid values should follow the naming pattern."""
        html = get_flow_studio_html()
        uiids = extract_uiids_from_html(html)

        all_errors = []
        for uiid, line in uiids:
            errors = validate_uiid(uiid)
            for error in errors:
                all_errors.append(f"Line {line}: {error}")

        if all_errors:
            error_report = "\n".join(all_errors)
            pytest.fail(f"Invalid data-uiid values found:\n{error_report}")

    def test_no_duplicate_uiids(self):
        """No duplicate data-uiid values should exist."""
        html = get_flow_studio_html()
        uiids = extract_uiids_from_html(html)

        seen: dict[str, int] = {}
        duplicates = []

        for uiid, line in uiids:
            if uiid in seen:
                duplicates.append(f"'{uiid}' appears at lines {seen[uiid]} and {line}")
            else:
                seen[uiid] = line

        if duplicates:
            pytest.fail("Duplicate data-uiid values found:\n" + "\n".join(duplicates))

    def test_required_regions_present(self):
        """All required UI regions should have data-uiid."""
        html = get_flow_studio_html()
        uiids = extract_uiids_from_html(html)

        # Extract unique regions from UIIDs
        present_regions = set()
        for uiid, _ in uiids:
            parts = uiid.split(".")
            if len(parts) >= 2:
                region = parts[1].split(":")[0]
                present_regions.add(region)

        # Required regions that must be present
        required = {"header", "sidebar", "canvas", "inspector"}

        missing = required - present_regions
        if missing:
            pytest.fail(f"Missing required UI regions: {', '.join(sorted(missing))}")

    def test_minimum_uiid_coverage(self):
        """Flow Studio should have a minimum number of data-uiid attributes."""
        html = get_flow_studio_html()
        uiids = extract_uiids_from_html(html)

        # We expect at least 25 unique UIIDs for reasonable coverage
        # (Current implementation has 30+ UIIDs)
        MIN_EXPECTED = 25

        if len(uiids) < MIN_EXPECTED:
            pytest.fail(
                f"Only {len(uiids)} data-uiid attributes found, expected at least {MIN_EXPECTED}. "
                "Add data-uiid to key interactive elements."
            )

    def test_header_elements_have_uiids(self):
        """Key header elements should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        # Expected header UIIDs
        expected_header = [
            "flow_studio.header",
            "flow_studio.header.search",
            "flow_studio.header.mode",
            "flow_studio.header.profile",  # Profile badge
        ]

        missing = [e for e in expected_header if e not in uiids]
        if missing:
            pytest.fail(f"Missing expected header UIIDs: {', '.join(missing)}")

    def test_profile_badge_uiid_exists(self):
        """Profile badge element should have data-uiid for automation."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        uiid = "flow_studio.header.profile"
        assert uiid in uiids, (
            f"Profile badge missing data-uiid='{uiid}'. "
            "This UIID is required for test automation to locate the profile indicator."
        )

    def test_sidebar_elements_have_uiids(self):
        """Key sidebar elements should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        # Expected sidebar UIIDs
        expected_sidebar = [
            "flow_studio.sidebar",
            "flow_studio.sidebar.run_selector",
            "flow_studio.sidebar.flow_list",
        ]

        missing = [e for e in expected_sidebar if e not in uiids]
        if missing:
            pytest.fail(f"Missing expected sidebar UIIDs: {', '.join(missing)}")

    def test_canvas_elements_have_uiids(self):
        """Key canvas elements should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        # Expected canvas UIIDs
        expected_canvas = [
            "flow_studio.canvas",
            "flow_studio.canvas.legend",
            "flow_studio.canvas.outline",
        ]

        missing = [e for e in expected_canvas if e not in uiids]
        if missing:
            pytest.fail(f"Missing expected canvas UIIDs: {', '.join(missing)}")


class TestUIIDConsistency:
    """Tests for UI ID consistency and stability."""

    def test_uiids_are_stable_across_loads(self):
        """data-uiid values should be consistent across multiple loads."""
        html1 = get_flow_studio_html()
        html2 = get_flow_studio_html()

        uiids1 = set(uiid for uiid, _ in extract_uiids_from_html(html1))
        uiids2 = set(uiid for uiid, _ in extract_uiids_from_html(html2))

        assert uiids1 == uiids2, "UIIDs should be identical across loads"

    def test_region_prefix_consistency(self):
        """All UIIDs under a region should start with that region."""
        html = get_flow_studio_html()
        uiids = extract_uiids_from_html(html)

        inconsistencies = []
        for uiid, line in uiids:
            parts = uiid.split(".")
            if len(parts) < 2:
                continue

            parts[1].split(":")[0]

            # Check that all parts after the region are valid
            for i, part in enumerate(parts[2:], start=2):
                component = part.split(":")[0]
                if not re.match(r"^[a-z][a-z0-9_]*$", component):
                    inconsistencies.append(
                        f"Line {line}: '{uiid}' has invalid component '{component}'"
                    )

        if inconsistencies:
            pytest.fail("UIID consistency errors:\n" + "\n".join(inconsistencies))


class TestRunHistoryUIIDs:
    """Tests for Run History panel data-uiid attributes.

    The Run History panel provides a list of previous runs in the sidebar.
    These UIIDs enable test automation to:
    - Locate the run history section
    - Filter runs by status/flow
    - Select specific runs from the list
    """

    def test_run_history_section_has_uiid(self):
        """Run history section container should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        uiid = "flow_studio.sidebar.run_history"
        assert uiid in uiids, (
            f"Run history section missing data-uiid='{uiid}'. "
            "This UIID is required for test automation to locate the run history panel."
        )

    def test_run_history_filter_has_uiid(self):
        """Run history filter should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        uiid = "flow_studio.sidebar.run_history.filter"
        assert uiid in uiids, (
            f"Run history filter missing data-uiid='{uiid}'. "
            "This UIID is required for test automation to interact with run filtering."
        )

    def test_run_history_list_has_uiid(self):
        """Run history list should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        uiid = "flow_studio.sidebar.run_history.list"
        assert uiid in uiids, (
            f"Run history list missing data-uiid='{uiid}'. "
            "This UIID is required for test automation to locate the list of runs."
        )

    def test_run_history_elements_have_uiids(self):
        """All key run history elements should have data-uiid."""
        html = get_flow_studio_html()
        uiids = {uiid for uiid, _ in extract_uiids_from_html(html)}

        # Expected run history UIIDs
        expected_run_history = [
            "flow_studio.sidebar.run_history",
            "flow_studio.sidebar.run_history.filter",
            "flow_studio.sidebar.run_history.list",
        ]

        missing = [e for e in expected_run_history if e not in uiids]
        if missing:
            pytest.fail(f"Missing expected run history UIIDs: {', '.join(missing)}")
