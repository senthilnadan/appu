1. System Overview
appu is a CLI-based REPL orchestrator that utilizes a decoupled UI component to manage interactions between a user and multiple concurrent LLM agents. It follows a "Human-as-a-Tool" pattern, utilizing the Model Context Protocol (MCP) for tool execution and safety gating.

2. Component Architecture
The system must be strictly decoupled into three primary layers:

The UI Controller (View/State): A standalone, headless component managing stdin/stdout and UI state.

The Orchestrator (Router): A LangGraph-based state machine managing agent execution and memory.

The Transport Layer (Queue): A thread-safe messaging system connecting the UI to the Agents.

3. The UI Controller Spec
The UI Controller must be implemented as a specialized class (e.g., AppuUI) that isolates the user from the backend.

3.1 UI States
IDLE: Standard appu > prompt.

PROCESSING: Foreground task is running (non-blocking for background, blocking for foreground).

INTERVENTION: A HITL interrupt is active. Prompt changes to appu ([options]) ?> .

3.2 Input Logic
Regex Triage:

^!.*: Dispatch to SystemCommandHandler.

.* !background$: Dispatch to BackgroundAgentPool.

.*: Dispatch to ForegroundAgent.

Buffer Preservation: If an interrupt occurs while the user is typing, the current buffer must be preserved and restored after the interrupt is resolved.

4. Human-In-The-Loop (HITL) Protocol
HITL is treated as a specialized "Tool" or "Interrupt" that suspends Agent execution.

4.1 MCP-Based Interrupt Schema
The communication between Agents and UI must use a JSON-RPC 2.0 structure:

{
  "jsonrpc": "2.0",
  "method": "ui/intervene",
  "params": {
    "ticket_id": "string",
    "type": "ASSERTION | CONSENT | CONTEXT",
    "prompt": "string",
    "options": ["yes", "no"] | null,
    "metadata": { "tool": "string", "risk_level": "orange|red" }
  }
}

4.2 Queue Multiplexing
The UI must maintain an Intervention Queue.

If multiple agents request HITL, the UI surfaces the foreground request first.

Background requests are signaled via a status indicator (e.g., appu [!] > ) and resolved via !alerts or context switching.

5. Technical Requirements
Language: Python 3.10+

Concurrency: Use threading or asyncio. If threading, use queue.Queue for thread-safe communication.

Persistence: Use a SQLite-based LangGraph checkpointer to ensure thread_id states survive application restarts.

I/O: Background tasks must never print directly to sys.stdout. All output must flow through the UI Controller's rendering engine.

6. System Commands (!Commands)
Command,Description
!exit,Gracefully terminate all threads and persistence layers.
!status,Show active foreground/background tasks and pending interrupts.
!clear,Clear terminal screen and reset the UI View state.
!save,Export the current session's message history and tool logs.

7. Mock Simulation for V0.1
The initial implementation should include a MockAgent that:

Receives a string.

Sleeps for 3 seconds (simulating latency).

Randomly triggers a ui/intervene request to test the queue and resumption logic.