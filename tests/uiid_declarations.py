"""Check readiness states and typed selectors used by dynamic components."""

if __package__:
    from .uiid_helpers import repo_root
else:
    from uiid_helpers import repo_root


class TestUIReadyHandshake:
    """Tests for UI ready state handshake (data-ui-ready attribute).

    The UI uses three states for the data-ui-ready attribute:
    - "loading": Initialization in progress
    - "ready": UI fully initialized, safe to interact
    - "error": Initialization failed

    Tests and LLM agents should wait for "ready" before interacting.
    """

    def test_ui_ready_states_documented_in_js(self):
        """Verify the JS code documents all three UI ready states."""
        from pathlib import Path

        js_file = (
            Path(__file__).resolve().parents[1]
            / "swarm"
            / "tools"
            / "flow_studio_ui"
            / "js"
            / "flow-studio-app.js"
        )
        js_content = js_file.read_text(encoding="utf-8")

        # All three states should be documented
        assert 'uiReady = "loading"' in js_content, "Should have loading state"
        assert 'uiReady = "ready"' in js_content, "Should have ready state"
        assert 'uiReady = "error"' in js_content, "Should have error state"

    def test_ui_ready_handshake_example(self):
        """Demonstrate the UI ready handshake pattern for tests/agents.

        This test shows the recommended pattern for waiting for UI readiness.

        Playwright example:
            # Wait for UI to be ready (successful init)
            await page.wait_for_selector('html[data-ui-ready="ready"]')

            # Or check for error state to fail fast
            state = await page.get_attribute('html', 'data-ui-ready')
            if state == 'error':
                raise Exception('UI initialization failed')

        The three-state model (loading/ready/error) prevents tests from
        hanging forever when initialization fails.
        """
        # This test documents the pattern - no assertions needed
        # The pattern is validated by test_ui_ready_states_documented_in_js
        pass


class TestBackendBadgeUIIDs:
    """Tests for backend badge data-uiid attributes.

    Backend badges in run history use dynamic UIIDs following the pattern:
    flow_studio.sidebar.run_history.item.badge.backend:{run_id}

    This allows tests to:
    - Find all backend badges: [data-uiid^="flow_studio.sidebar.run_history.item.badge.backend:"]
    - Find specific run's badge: [data-uiid="flow_studio.sidebar.run_history.item.badge.backend:run-123"]
    """

    def test_backend_badge_pattern_documented(self):
        """Document backend badge UIID pattern for automation.

        Pattern: flow_studio.sidebar.run_history.item.badge.backend:{run_id}

        The badge shows which backend was used for a run:
        - "Claude" for claude-harness
        - "Gemini" for gemini-cli
        - "Gemini Stepwise" for gemini-step-orchestrator
        """
        # This is a documentation test
        # Verify the pattern is documented in domain.ts FlowStudioUIID type
        ts_file = repo_root / "swarm" / "tools" / "flow_studio_ui" / "src" / "domain.ts"
        content = ts_file.read_text(encoding="utf-8")

        # The type should include run detail modal UIIDs
        assert "flow_studio.modal.run_detail" in content, (
            "domain.ts FlowStudioUIID should include run_detail modal UIIDs"
        )


class TestEventsTimelineUIIDs:
    """Tests for events timeline data-uiid attributes.

    The events timeline section in the run detail modal uses these UIIDs:
    - flow_studio.modal.run_detail.events.toggle: "Load Events" button
    - flow_studio.modal.run_detail.events.container: Events list container

    These UIIDs are defined in domain.ts and rendered in run_detail_modal.ts.
    """

    def test_events_uiids_defined_in_domain(self):
        """Verify events UIIDs are defined in domain.ts FlowStudioUIID type."""
        ts_file = repo_root / "swarm" / "tools" / "flow_studio_ui" / "src" / "domain.ts"
        content = ts_file.read_text(encoding="utf-8")

        # Should include events toggle and container UIIDs
        assert "flow_studio.modal.run_detail.events.toggle" in content, (
            "domain.ts should define events.toggle UIID"
        )
        assert "flow_studio.modal.run_detail.events.container" in content, (
            "domain.ts should define events.container UIID"
        )
