import pytest
import asyncio
from appu.transport.queue_manager import QueueManager
from appu.ui.appu_ui import AppuUI
from appu.mcp.host_bridge import MCPHostBridge

@pytest.fixture
def input_queue():
    return QueueManager()

@pytest.fixture
def message_queue():
    return QueueManager()

from unittest.mock import MagicMock

@pytest.fixture
def ui(input_queue, message_queue):
    app = AppuUI(input_queue, message_queue)
    app.app = MagicMock()
    return app

@pytest.fixture
def host_bridge(message_queue):
    return MCPHostBridge(message_queue)

@pytest.mark.asyncio
async def test_pattern_text(host_bridge, ui, message_queue):
    """Verify ask_user_for_text -> UI Prompt"""
    # 1. Agent calls tool
    asyncio.create_task(host_bridge.call_tool("ask_user_for_text", {
        "prompt": "What is your name?",
        "placeholder": "Ex: John Doe"
    }))
    
    # 2. Bridge puts on queue
    msg = await message_queue.get()
    assert msg.topic == "ui.intervene"
    assert msg.payload["pattern"] == "TEXT"
    
    # 3. UI renders
    await ui.display_message(msg)
    assert "appu (What is your name?) [Ex: John Doe] ?>" in ui.status_text
    assert ui.pending_intervention is not None

@pytest.mark.asyncio
async def test_pattern_choice(host_bridge, ui, message_queue):
    """Verify ask_user_for_choice -> UI Prompt"""
    # 1. Agent calls tool
    asyncio.create_task(host_bridge.call_tool("ask_user_for_choice", {
        "prompt": "Pick a color",
        "options": ["Red", "Blue"]
    }))
    
    # 2. Bridge puts on queue
    msg = await message_queue.get()
    assert msg.topic == "ui.intervene"
    assert msg.payload["pattern"] == "CHOICE"
    
    # 3. UI renders
    await ui.display_message(msg)
    # Expected: [1. Red, 2. Blue]
    assert "1. Red" in ui.status_text
    assert "2. Blue" in ui.status_text
    assert "appu (Pick a color)" in ui.status_text

@pytest.mark.asyncio
async def test_pattern_rating(host_bridge, ui, message_queue):
    """Verify ask_user_for_rating -> UI Prompt"""
    # 1. Agent calls tool
    asyncio.create_task(host_bridge.call_tool("ask_user_for_rating", {
        "prompt": "Rate us",
        "min_value": 1,
        "max_value": 10
    }))
    
    # 2. Bridge puts on queue
    msg = await message_queue.get()
    assert msg.topic == "ui.intervene"
    assert msg.payload["pattern"] == "RATING"
    
    # 3. UI renders
    await ui.display_message(msg)
    assert "appu (Rate us) [1-10] ?>" in ui.status_text
