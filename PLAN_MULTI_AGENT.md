# Multi-Agent Dispatch Implementation Plan

## Goal
Enable the system to route commands to specific agents based on prefixes (e.g., `@security`), while maintaining a default fallback (`@appu`).

## Components

### 1. InputOrchestrator (`appu/orchestrator.py`)
-   **Update**: Change `__init__` to accept a `registry` (dict of name -> runner).
-   **Logic**:
    -   Parse input for `@name` prefix.
    -   If prefix matches registry, strip prefix and dispatch to that agent.
    -   If no prefix, dispatch to `default` agent.
-   **Background Tasks**: Ensure `!background` suffix logic works for *any* selected agent.

### 2. Main Router (`main.py`)
-   **Update**:
    -   Instantiate `agent_default` (MockAgent) and `agent_security` (MockAgent).
    -   Register them with names `appu` and `security`.
    -   Pass registry to `InputOrchestrator`.

## Verification Strategy
-   **AC-2.4 Resource Dispatch**: Test `orchestrator.handle_input("@security scan")` calls security agent.
-   **AC-2.5 Background Isolation**: Test `@security scan !background` runs appropriately.
-   **AC-2.6 Unified HITL**: Ensure logic in `MockAgent` (which is shared) triggers `ui_intervene` correctly regardless of which instance it is, and that the single `host_bridge` handles it.

## Note on "MockAgent"
Since `MockAgent` is generic, we can just instantiate two instances of it. We might give them distinct names/IDs for logging clarity if needed, but for now they are functionally identical "workers".
