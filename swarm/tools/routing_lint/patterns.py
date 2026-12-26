"""Ordered legacy and V3 routing patterns shared by the scanner and public API."""

# =============================================================================
# LEGACY PATTERNS - These indicate deprecated routing vocabulary (violations)
# =============================================================================
LEGACY_VIOLATION_PATTERNS = [
    # Enum-style route_to_flow with numbers
    (
        r"route_to_flow:\s*[1-7]",
        "route_to_flow with numeric value (use routing: INJECT_FLOW + target instead)",
    ),
    (
        r"route_to_flow:\s*\d+",
        "route_to_flow with numeric value (use routing: INJECT_FLOW + target instead)",
    ),
    # Pattern in schema definitions
    (
        r"route_to_flow:\s*1\|2\|3\|4\|5\|6\|7",
        "route_to_flow enum schema (deprecated; use V3 routing decisions)",
    ),
    # route_to_agent with specific agent name (not null)
    (
        r"route_to_agent:\s*[a-z]+-[a-z]+",
        "route_to_agent with specific agent (use routing: DETOUR + target instead)",
    ),
    # Backtick-quoted versions (in docs)
    (r"`route_to_flow:\s*\d+`", "route_to_flow example with number (update docs to V3 routing)"),
    (
        r"`route_to_agent:\s*[a-z]+-",
        "route_to_agent example with agent (update docs to V3 routing)",
    ),
]

# Legacy patterns that are warnings (acceptable in transition docs but should be removed)
LEGACY_WARNING_PATTERNS = [
    # Generic mentions that might be documentation of deprecation
    (r'"route_to_flow":\s*null', "route_to_flow null in JSON (remove field entirely)"),
    (r'"route_to_agent":\s*null', "route_to_agent null in JSON (remove field entirely)"),
    # Bare mentions of the old field names (might be intentional deprecation docs)
    (
        r"route_to_flow",
        "mention of deprecated route_to_flow (verify this is deprecation documentation)",
    ),
    (
        r"route_to_agent",
        "mention of deprecated route_to_agent (verify this is deprecation documentation)",
    ),
]

# =============================================================================
# V3 ROUTING PATTERNS - Valid vocabulary for graph-native routing
# =============================================================================

# Valid routing decision values
VALID_ROUTING_DECISIONS = {"CONTINUE", "DETOUR", "INJECT_FLOW", "INJECT_NODES", "EXTEND_GRAPH"}

# Valid recommended_action values
# NOTE: recommended_action can use either:
#   - Action vocabulary: PROCEED, RERUN, BOUNCE, FIX_ENV
#   - Routing vocabulary: CONTINUE, DETOUR, INJECT_FLOW, INJECT_NODES, EXTEND_GRAPH
# This flexibility allows agents to recommend routing decisions directly
VALID_RECOMMENDED_ACTIONS = {
    # Action vocabulary
    "PROCEED",
    "RERUN",
    "BOUNCE",
    "FIX_ENV",
    # Routing vocabulary (agents can recommend routing decisions)
    "CONTINUE",
    "DETOUR",
    "INJECT_FLOW",
    "INJECT_NODES",
    "EXTEND_GRAPH",
}

# Patterns to validate new routing vocabulary is well-formed
# These patterns are intentionally specific to avoid false positives
NEW_ROUTING_VALIDATION_PATTERNS = [
    # decision field with invalid value (JSON format, typically in routing decision logs)
    # Only matches when decision appears to be a routing decision (has routing-like context)
    (
        r'"decision":\s*"([^"]+)"(?=.*"(target|justification|offroad|source_node)")',
        "decision_field",
        lambda m: m.group(1) not in VALID_ROUTING_DECISIONS,
        "invalid decision value (must be CONTINUE|DETOUR|INJECT_FLOW|INJECT_NODES|EXTEND_GRAPH)",
    ),
    # routing field with explicit routing decision value (YAML style in prompts/specs)
    # Must be followed by a recognized routing decision value, not just any word
    # Pattern: `routing: VALUE` where VALUE is ALL_CAPS
    (
        r"^\s*[-*]?\s*routing:\s*([A-Z][A-Z_]+)\s*(?:,|$|\()",
        "routing_field_yaml",
        lambda m: m.group(1) not in VALID_ROUTING_DECISIONS
        and m.group(1) not in {"MERGE", "SKIP", "NULL"},
        "invalid routing value (must be CONTINUE|DETOUR|INJECT_FLOW|INJECT_NODES|EXTEND_GRAPH)",
    ),
    # routing field in JSON format
    (
        r'"routing":\s*"([A-Z][A-Z_]+)"',
        "routing_field_json",
        lambda m: m.group(1) not in VALID_ROUTING_DECISIONS,
        "invalid routing value (must be CONTINUE|DETOUR|INJECT_FLOW|INJECT_NODES|EXTEND_GRAPH)",
    ),
    # recommended_action with invalid value (both YAML and JSON contexts)
    (
        r"recommended_action:\s*(PROCEED|RERUN|BOUNCE|FIX_ENV|[A-Z][A-Z_]+)",
        "recommended_action_field",
        lambda m: m.group(1) not in VALID_RECOMMENDED_ACTIONS,
        "invalid recommended_action value (must be PROCEED|RERUN|BOUNCE|FIX_ENV)",
    ),
    # recommended_action in JSON format
    (
        r'"recommended_action":\s*"([A-Z][A-Z_]+)"',
        "recommended_action_json",
        lambda m: m.group(1) not in VALID_RECOMMENDED_ACTIONS,
        "invalid recommended_action value (must be PROCEED|RERUN|BOUNCE|FIX_ENV)",
    ),
]

# Patterns that indicate correct NEW routing usage (for info/stats)
NEW_ROUTING_VALID_PATTERNS = [
    (
        r'"decision":\s*"(CONTINUE|DETOUR|INJECT_FLOW|INJECT_NODES|EXTEND_GRAPH)"',
        "valid decision field",
    ),
    (
        r"routing:\s*(CONTINUE|DETOUR|INJECT_FLOW|INJECT_NODES|EXTEND_GRAPH)\b",
        "valid routing field",
    ),
    (r"recommended_action:\s*(PROCEED|RERUN|BOUNCE|FIX_ENV)\b", "valid recommended_action field"),
    (r'"target":\s*"[a-z]+-?[a-z]*"', "target field for routing"),
    (r"inject_flow:\s*[a-z]+", "inject_flow target"),
]

# Combine legacy patterns for backward compatibility with existing code
VIOLATION_PATTERNS = LEGACY_VIOLATION_PATTERNS
WARNING_PATTERNS = LEGACY_WARNING_PATTERNS
