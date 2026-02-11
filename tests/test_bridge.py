import pytest
import asyncio
from appu.transport.queue_manager import QueueManager
from appu.mcp.host_bridge import MCPHostBridge

@pytest.fixture
def queue_manager():
    return QueueManager()

@pytest.fixture
def host_bridge(queue_manager):
    return MCPHostBridge(queue_manager)

@pytest.mark.asyncio
async def test_bridge_call_tool_creates_ticket(host_bridge, queue_manager):
    """
    Verify that call_tool("ui_intervene", ...) creates a ticket and puts a message on the queue.
    """
    params = {
        "prompt": "Test Prompt",
        "type": "CONSENT"
    }
    
    # 1. Call tool (creates future)
    future = asyncio.create_task(host_bridge.call_tool("ui_intervene", params))
    await asyncio.sleep(0.01)
    
    # 2. Check Queue
    assert not queue_manager._queue.empty()
    msg = await queue_manager.get()
    
    assert msg.topic == "ui.intervene"
    assert msg.payload['prompt'] == "Test Prompt"
    assert "ticket_id" in msg.payload
    
    ticket_id = msg.payload['ticket_id']
    assert ticket_id in host_bridge.pending_futures
    assert not host_bridge.pending_futures[ticket_id].done()
    
    # Clean up
    future.cancel()

@pytest.mark.asyncio
async def test_bridge_resolve_ticket_completes_future(host_bridge):
    """
    Verify that resolve_ticket(ticket_id, value) completes the future with the value.
    """
    ticket_id = "test-ticket-123"
    # Manually inject future as create_future is not public API
    future = asyncio.get_running_loop().create_future()
    host_bridge.pending_futures[ticket_id] = future
    
    assert not future.done()
    
    await host_bridge.resolve_ticket(ticket_id, "APPROVED")
    
    assert future.done()
    assert future.result() == "APPROVED"
    # Note: pending_futures entry is removed by the consumer of the future (via finally block),
    # not by resolve_ticket itself. resolve_ticket just sets result.
    # So we don't assert removal here unless we simulate the consumer task.

@pytest.mark.asyncio
async def test_bridge_emit_log(host_bridge, queue_manager):
    """
    Verify that call_tool("emit_log", ...) puts a log message on the queue.
    """
    # Params key is 'text', not 'message' based on implementation
    await host_bridge.call_tool("emit_log", {"text": "Log entry"})
    
    msg = await queue_manager.get()
    assert msg.topic == "agent.completion" # Mapped to completion/log
    assert "Log entry" in msg.payload

@pytest.mark.asyncio
async def test_bridge_list_tools(host_bridge):
    """
    Verify list_tools returns the correct tool definitions.
    """
    tools = await host_bridge.list_tools()
    
    assert isinstance(tools, list)
    assert len(tools) >= 5
    
    # Check for specific tools
    tool_names = [t["name"] for t in tools]
    assert "ask_user_for_text" in tool_names
    assert "ask_user_for_choice" in tool_names
    assert "ask_user_for_consent" in tool_names
    assert "ask_user_for_rating" in tool_names
    assert "emit_log" in tool_names
    
    # Verify schema structure (spot check)
    text_tool = next(t for t in tools if t["name"] == "ask_user_for_text")
    assert "prompt" in text_tool["inputSchema"]["properties"]
    assert "placeholder" in text_tool["inputSchema"]["properties"]
