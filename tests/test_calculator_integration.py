import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from appu.transport.queue_manager import QueueManager, Message
from appu.kernel import AppuKernel
from appu.orchestrator import InputOrchestrator
from appu.agent.spec import AgentSpec
from appu.agent.calculator import CalculatorAgent
from appu.tools.math_basic import add, sub, mul, div
from appu.mcp.host_bridge import MCPHostBridge

@pytest.mark.asyncio
async def test_calculator_end_to_end():
    """
    Verifies full flow: Input -> Orchestrator -> Kernel -> Factory -> Calc Agent -> Native Tool -> Bridge -> Queue
    """
    # 1. Setup Queues
    input_queue = QueueManager()
    message_queue = QueueManager()
    ui_queue = QueueManager()
    
    # 2. Bridge (Mocked for speed, but using real class structure if needed)
    # We use real bridge logic for the queue part, but mock the consumer/sending if needed
    host_bridge = MCPHostBridge(message_queue)
    host_bridge.start()
    
    # 3. Kernel & Registry
    registry = {
        "calc": AgentSpec(
            agent_class=CalculatorAgent,
            config={},
            native_tools=[add, sub, mul, div]
        )
    }
    
    kernel = AppuKernel(message_queue, registry, adapter=host_bridge)
    kernel.subscribe("ui.response", host_bridge.queue) # Output from UI
    # We want to capture logs. Logs go to 'emit_log' tool -> Bridge -> where?
    # Bridge 'emit_log' sends 'ui.intervene' (legacy) or just prints?
    # Let's check bridge implementation of 'emit_log'.
    # It likely sends to queue if we configured it, or we can spy on it.
    
    # Spy on host_bridge.call_tool to verify log emission
    # But wait, the factory uses the ADAPTER. Here accessing host_bridge directly.
    # We can spy on host_bridge.call_tool
    
    original_call_tool = host_bridge.call_tool
    host_bridge.call_tool = AsyncMock(side_effect=original_call_tool)
    
    kernel.start()
    
    # 4. Orchestrator
    orchestrator = InputOrchestrator(input_queue, message_queue, ["calc"], default_agent="calc")
    await orchestrator.start()
    
    try:
        # 5. Send Input
        # "@calc add 20 22"
        await input_queue.put(Message("input.raw", payload="@calc add 20 22"))
        
        # 6. Wait for processing
        await asyncio.sleep(0.5)
        
        # 7. Verify Result
        # The agent calls `emit_log`.
        # `host_bridge.call_tool("emit_log", ...)` should be called.
        
        # Check call args
        found = False
        for call in host_bridge.call_tool.call_args_list:
            args, kwargs = call
            if args[0] == "emit_log" and "Result: 42.0" in args[1]["text"]:
                found = True
                break
        
        assert found, "Calculator did not emit correct result '42.0'"
        
    finally:
        await kernel.stop()
        await orchestrator.stop()
        await host_bridge.stop()
