# Event-Driven Architecture Refactor Plan

## Goal
Decouple the UI from Agent logic and introduce an `InputOrchestrator` to handle command dispatching. The UI becomes a dumb components that emits events and renders messages.

## Components

### 1. AppuUI (Simplified)
-   **Responsibilities**:
    -   Render TUI.
    -   Capture user input.
    -   **Logic**: If `pending_intervention`, emit `ui.response`. Else emit `user.input`.
    -   **Removed**: `process_queue` loop (moved to Main Router), `process_command` injection shim.
-   **Method**: `display_message(msg: Message)` replaces internal consumption.

### 2. InputOrchestrator (`appu/orchestrator.py`)
-   **Responsibilities**:
    -   Handle `user.input` messages.
    -   Dispatch to Agents (MockAgent).
-   **Input**: `text`.
-   **Logic**: Parse `!background` or default, call specific Agent.

### 3. Central Router (`main.py`)
-   **Responsibilities**:
    -   Owns the `queue.get()` loop.
    -   Routes messages:
        -   `user.input` -> `InputOrchestrator`
        -   `ui.response` -> `MCPHostBridge`
        -   `ui.intervene` / `agent.completion` -> `AppuUI.display_message`

## Verification (AC-2.1)
-   UI code must have zero imports of Agent or Bridge (already true).
-   UI code must have zero knowledge of *how* commands are processed (assured by `user.input` generic topic).
-   HITL Transparency: `ui.intervene` flows Router -> UI directly, bypassing `InputOrchestrator`.

## Implementation Steps
1.  Create `appu/orchestrator.py`.
2.  Refactor `AppuUI` to remove `run()` loop complexity and expose `submit_input` and `display_message`.
3.  Rewrite `main.py` to implement the Router Loop.
4.  Update tests to reflect new wiring.
