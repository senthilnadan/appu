import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from appu.orchestrator import InputOrchestrator
from appu.agent.mock_agent import MockAgent
from appu.kernel import AppuKernel
from appu.transport.queue_manager import Message

@pytest.fixture
def input_queue():
    from appu.transport.queue_manager import QueueManager
    return QueueManager()

@pytest.fixture
def message_queue():
    from appu.transport.queue_manager import QueueManager
    return QueueManager()

@pytest.fixture
def host_bridge(message_queue):
    from appu.mcp.host_bridge import MCPHostBridge
    return MCPHostBridge(message_queue)

@pytest.mark.asyncio
async def test_ac2_4_resource_dispatch(input_queue, message_queue):
    """
    AC-2.4: Resource Dispatch
    Verify Orchestrator parses input and emits user.input with correct agent_id.
    """
    registry_keys = ["appu", "security"]
    orchestrator = InputOrchestrator(input_queue, message_queue, registry_keys, default_agent="appu")
    await orchestrator.start()
    
    # Test 1: Explicit @security
    await input_queue.put(Message(topic="input.raw", payload="@security scan all", priority=1))
    
    # Wait for processing
    await asyncio.sleep(0.05)
    
    # Check Queue for user.input
    assert not message_queue._queue.empty()
    msg = await message_queue.get()
    
    assert msg.topic == "user.input"
    assert msg.payload["agent_id"] == "security"
    assert msg.payload["command"] == "scan all"
    
    # Test 2: Explicit @appu
    await input_queue.put(Message(topic="input.raw", payload="@appu help", priority=1))
    await asyncio.sleep(0.05)
    
    msg = await message_queue.get()
    assert msg.topic == "user.input"
    assert msg.payload["agent_id"] == "appu"
    assert msg.payload["command"] == "help"
    
    # Test 3: Default (no prefix)
    await input_queue.put(Message(topic="input.raw", payload="do something", priority=1))
    await asyncio.sleep(0.05)
    
    msg = await message_queue.get()
    assert msg.topic == "user.input"
    assert msg.payload["agent_id"] == "appu"
    
    await orchestrator.stop()


@pytest.mark.asyncio
async def test_ac2_5_background_isolation(input_queue, message_queue):
    """
    AC-2.5: Background Isolation
    Verify Orchestrator sets background flag in payload.
    """
    orchestrator = InputOrchestrator(input_queue, message_queue, ["security"], default_agent="appu")
    await orchestrator.start()
    
    await input_queue.put(Message(topic="input.raw", payload="@security long_scan !background", priority=1))
    await asyncio.sleep(0.05)
    
    msg = await message_queue.get()
    assert msg.topic == "user.input"
    assert msg.payload["agent_id"] == "security"
    assert msg.payload["command"] == "long_scan"
    assert msg.payload["background"] is True
    
    await orchestrator.stop()

@pytest.mark.asyncio
async def test_ac2_6_unified_hitl(input_queue, message_queue, host_bridge):
    """
    AC-2.6: Unified HITL integration test.
    We need to construct the full stack (Kernel + Orchestrator) to verify execution.
    """
    # Setup Independent Queues
    from appu.transport.queue_manager import QueueManager
    ui_queue = QueueManager()
    
    # Configure Host Bridge with internal queue
    host_bridge.start()
    
    # Registry with AgentSpecs
    from appu.agent.spec import AgentSpec
    
    registry = {
        "appu": AgentSpec(agent_class=MockAgent, config={"behavior": "intervention"}),
        "security": AgentSpec(agent_class=MockAgent, config={"behavior": "intervention"})
    }
    
    # Core Components
    # Mock UI to receive messages (consumes ui_queue manually or via mock)
    ui = MagicMock()
    ui.running = True
    ui.display_message = AsyncMock()
    
    agent_names = list(registry.keys())
    orchestrator = InputOrchestrator(input_queue, message_queue, agent_names, default_agent="appu")
    
    # Kernel (Generic Router)
    kernel = AppuKernel(message_queue, registry, adapter=host_bridge)
    kernel.subscribe("ui.intervene", ui_queue)
    kernel.subscribe("agent.completion", ui_queue)
    kernel.subscribe("ui.response", host_bridge.queue)
    
    # Start everything
    await orchestrator.start()
    kernel.start()
    
    # UI Consumer Task (Mock)
    async def ui_consumer():
        while True:
            try:
                 msg = await ui_queue.get()
                 await ui.display_message(msg)
            except asyncio.CancelledError:
                 break
    ui_task = asyncio.create_task(ui_consumer())
    
    try:
        # 1. Trigger Appu Intervention via Raw Input
        await input_queue.put(Message(topic="input.raw", payload="@appu trigger", priority=1))
        
        # Wait for Kernel -> Agent -> Bridge -> Queue -> UI
        await asyncio.sleep(0.8) # Wait for agent execution + sleep
        
        # Verify Bridge State
        assert len(host_bridge.pending_futures) == 1
        ticket_id = list(host_bridge.pending_futures.keys())[0]
        
        # Resolve (Simulate UI Response)
        # Kernel handles 'ui.response' -> Bridge resolve
        await message_queue.put(Message(topic="ui.response", payload={"ticket_id": ticket_id, "value": "yes"}, priority=0))
        await asyncio.sleep(0.2)
        
        assert len(host_bridge.pending_futures) == 0
        
    finally:
        # Cleanup
        await orchestrator.stop()
        await kernel.stop()
        await host_bridge.stop()
        ui_task.cancel()
        try:
            await ui_task
        except asyncio.CancelledError:
            pass
