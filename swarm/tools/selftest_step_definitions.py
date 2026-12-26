"""Selftest step definitions keyed by the IDs in selftest_config.

Use the caller's enum types so script and package imports each construct
their own records without importing the registry while it is being built.
"""


def step_definitions(tier, severity, category):
    """Return fresh options for each step, including its ordered command list."""
    return {
        "core-checks": dict(
            name="Core Checks",
            description="Python tooling checks (ruff linting + compile validation)",
            tier=tier.KERNEL,
            severity=severity.CRITICAL,
            category=category.CORRECTNESS,
            command=[
                "uv run ruff check swarm/tools swarm/validator",
                "uv run python -m compileall -x '_archive' swarm/tools swarm/validator",
            ],
            allow_fail_in_degraded=False,
        ),
        "skills-governance": dict(
            name="Skills Governance",
            description="Skills linting and formatting",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.GOVERNANCE,
            command=[
                "uv run swarm/tools/skills_lint.py",
            ],
            allow_fail_in_degraded=True,
        ),
        "agents-governance": dict(
            name="Agents Governance",
            description="Agent definitions linting and formatting",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.GOVERNANCE,
            command=[
                "uv run swarm/tools/validate_swarm.py --check-modified",
            ],
            allow_fail_in_degraded=True,
        ),
        "bdd": dict(
            name="BDD",
            description="BDD scenarios (cucumber features)",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.CORRECTNESS,
            command=[
                "uv run swarm/tools/bdd_validator.py",
            ],
            allow_fail_in_degraded=True,
        ),
        "ac-status": dict(
            name="AC Status",
            description="Validate acceptance criteria coverage",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.GOVERNANCE,
            command=[
                "echo 'Checking AC coverage status...'",
                "true",  # Placeholder; would read from build artifacts
            ],
            allow_fail_in_degraded=True,
        ),
        "policy-tests": dict(
            name="Policy Tests",
            description="OPA/Conftest policy validation",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.GOVERNANCE,
            command=[
                "echo 'Running policy checks...'",
                "true",  # Placeholder; would run OPA if installed
            ],
            allow_fail_in_degraded=True,
        ),
        "devex-contract": dict(
            name="DevEx Contract",
            description="Developer experience contract (flows, commands, skills)",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.GOVERNANCE,
            command=[
                "uv run swarm/tools/validate_swarm.py",
                "uv run swarm/tools/gen_flows.py --check",
                "uv run swarm/tools/gen_adapters.py --platform claude --mode check-all",
            ],
            allow_fail_in_degraded=True,
        ),
        "graph-invariants": dict(
            name="Graph Invariants",
            description="Governance graph connectivity and invariants",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.GOVERNANCE,
            command=[
                "echo 'Flow graph invariants: validated by check-flows step'",
            ],
            allow_fail_in_degraded=True,
        ),
        "flowstudio-smoke": dict(
            name="Flow Studio Smoke",
            description="Flow Studio selftest summary check (in-process, no HTTP)",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.GOVERNANCE,
            command=[
                "uv run python -m swarm.tools.flow_studio_smoke",
            ],
            allow_fail_in_degraded=True,
            timeout=15,  # Fast in-process path; generous margin over ~5-10s typical
        ),
        "gemini-stepwise-tests": dict(
            name="Gemini Stepwise Tests",
            description="Unit tests for GeminiStepwiseBackend orchestration",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.CORRECTNESS,
            command=[
                "uv run pytest tests/test_gemini_stepwise_backend.py -v --tb=short",
            ],
            allow_fail_in_degraded=True,
            timeout=120,
        ),
        "claude-stepwise-tests": dict(
            name="Claude Stepwise Tests",
            description="Unit tests for ClaudeStepwiseBackend orchestration",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.CORRECTNESS,
            command=[
                "uv run pytest tests/test_claude_stepwise_backend.py -v --tb=short",
            ],
            allow_fail_in_degraded=True,
            timeout=120,
        ),
        "runs-gc-dry-check": dict(
            name="Runs GC Health Check",
            description="Validate runs garbage collection is operational",
            tier=tier.GOVERNANCE,
            severity=severity.WARNING,
            category=category.GOVERNANCE,
            command=["uv run swarm/tools/runs_gc.py list"],
            allow_fail_in_degraded=True,
            timeout=60,
        ),
        "ac-coverage": dict(
            name="AC Coverage",
            description="Acceptance criteria coverage thresholds",
            tier=tier.OPTIONAL,
            severity=severity.INFO,
            category=category.GOVERNANCE,
            command=[
                "echo 'Checking AC coverage thresholds...'",
                "true",  # Placeholder; would check coverage % against target
            ],
            allow_fail_in_degraded=False,
        ),
        "provider-env-check": dict(
            name="Provider Env Check",
            description="Validate provider environment variables for stepwise backends",
            tier=tier.GOVERNANCE,
            severity=severity.INFO,
            category=category.GOVERNANCE,
            command=[
                "uv run swarm/tools/provider_env_check.py",
            ],
            allow_fail_in_degraded=True,
            timeout=30,
        ),
        "wisdom-smoke": dict(
            name="Wisdom Smoke",
            description="Validate wisdom summarizer and aggregator tools",
            tier=tier.GOVERNANCE,
            severity=severity.INFO,
            category=category.GOVERNANCE,
            command=[
                "uv run swarm/tools/wisdom_summarizer.py stepwise-claude --dry-run --output quiet",
                "uv run swarm/tools/wisdom_aggregate_runs.py --output /dev/null",
            ],
            allow_fail_in_degraded=True,
            timeout=60,
        ),
        "extras": dict(
            name="Extras",
            description="Experimental and additional checks",
            tier=tier.OPTIONAL,
            severity=severity.INFO,
            category=category.GOVERNANCE,
            command=[
                "echo 'Running experimental checks...'",
                "true",  # Placeholder for future experimental checks
            ],
            allow_fail_in_degraded=False,
        ),
    }
