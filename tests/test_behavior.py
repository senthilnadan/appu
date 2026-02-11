import pytest
import pytest_asyncio
import asyncio
from appu.transport.queue_manager import QueueManager, Message
from appu.mcp.host_bridge import MCPHostBridge
from appu.ui.appu_ui import AppuUI
from appu.agent.mock_agent import MockAgent
from appu.kernel import AppuKernel
from unittest.mock import MagicMock, AsyncMock

# --- Fixtures ---
@pytest.fixture
def input_queue():
    return QueueManager()

@pytest.fixture
def message_queue():
    return QueueManager()

@pytest.fixture
def ui_queue():
    return QueueManager()

@pytest_asyncio.fixture
async def host_bridge(message_queue):
    bridge = MCPHostBridge(message_queue)
    bridge.start()
    yield bridge
    await bridge.stop()

@pytest_asyncio.fixture
async def ui(input_queue, message_queue, ui_queue):
    app = AppuUI(input_queue, message_queue, ui_queue=ui_queue)
    app.app = MagicMock() # Mock prompt_toolkit app
    app.display_message = AsyncMock(wraps=app.display_message) # Spy on display_message
    
    # Start UI consumer (mocking run)
    app.consumer_task = asyncio.create_task(app._consumer_loop())
    yield app
    if app.consumer_task:
        app.consumer_task.cancel()
        try:
            await app.consumer_task
        except asyncio.CancelledError:
            pass

# --- Tests ---

@pytest.mark.asyncio
async def test_handshake_protocol_full_loop(message_queue, host_bridge, ui, ui_queue):
    """
    Verifies the full Handshake Protocol with Decoupled Kernel.
    Agent -> Bridge -> Message Queue -> Kernel -> UI Queue -> UI -> User Input -> Message Queue -> Kernel -> Bridge Queue -> Bridge -> Agent
    """
    # 1. Setup Environment
    # Use AgentSpec for Registry
    from appu.agent.spec import AgentSpec
    
    registry = {
        "test_agent": AgentSpec(
            agent_class=MockAgent,
            config={"behavior": "intervention"}
        )
    }
    
    # Start Kernel (The Router)
    kernel = AppuKernel(message_queue, registry, adapter=host_bridge) # Inject bridge as adapter
    kernel.subscribe("ui.intervene", ui_queue)
    kernel.subscribe("agent.completion", ui_queue)
    kernel.subscribe("ui.response", host_bridge.queue)
    kernel.start()
    
    try:
        # 2. Start Agent Task directly (Simulating Kernel execution or manual trigger)
        # We use the factory logic or manually instantiate to test behavior
        agent = MockAgent(behavior="intervention")
        agent_task = asyncio.create_task(agent.run_task("trigger", tool_handler=host_bridge.call_tool))
        
        # 3. Wait for Intervention to reach UI
        # We check if UI received the message via the mocked display_message or state
        for _ in range(20):
            if ui.pending_intervention:
                break
            await asyncio.sleep(0.05)
        
        # 4. Assert UI State
        assert ui.pending_intervention is not None
        assert ui.pending_intervention.get("ticket_id") 
        ticket_id = ui.pending_intervention["ticket_id"]
        
        # 4. Simulate User Input ("yes")
        # This triggers submit_input -> ui.response -> Message Queue -> Kernel -> Bridge Queue -> Bridge
        await ui.submit_input("yes")
        
        # 5. Wait for Agent Completion
        await agent_task
        
    finally:
        await kernel.stop()
        
@pytest.mark.asyncio
async def test_multi_agent_unified_hitl(message_queue, host_bridge, ui, ui_queue):
    """
    Verifies AC-2.6: Multiple agents sharing the bridge/UI loop via Kernel.
    """
    agent1 = MockAgent(behavior="intervention")
    agent2 = MockAgent(behavior="intervention")
    
    # Registry - though we run manually here for precise control
    registry = {}
    
    kernel = AppuKernel(message_queue, registry, adapter=host_bridge)
    kernel.subscribe("ui.intervene", ui_queue)
    kernel.subscribe("agent.completion", ui_queue)
    kernel.subscribe("ui.response", host_bridge.queue)
    kernel.start()
    
    try:
        # --- Agent 1 ---
        task1 = asyncio.create_task(agent1.run_task("cmd1", tool_handler=host_bridge.call_tool))
        
        # Wait for UI
        for _ in range(20):
            if ui.pending_intervention: break
            await asyncio.sleep(0.05)
        
        # Verify bridge has pending ticket
        assert len(host_bridge.pending_futures) == 1
        ticket_id = list(host_bridge.pending_futures.keys())[0]
        
        # Resolve
        await ui.submit_input("yes")
        await task1
        
        # Verify UI reset
        assert ui.pending_intervention is None
        
        # --- Agent 2 ---
        task2 = asyncio.create_task(agent2.run_task("cmd2", tool_handler=host_bridge.call_tool))
        await asyncio.sleep(0.6)
        
        # Verify bridge has NEW pending ticket
        assert len(host_bridge.pending_futures) == 1
        ticket_id_2 = list(host_bridge.pending_futures.keys())[0]
        assert ticket_id_2 != ticket_id
        
        await ui.submit_input("no")
        await task2
        
    finally:
        await kernel.stop()
