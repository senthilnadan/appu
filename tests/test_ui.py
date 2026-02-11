import pytest
import asyncio
from unittest.mock import MagicMock
from appu.transport.queue_manager import QueueManager, Message
from appu.ui.appu_ui import AppuUI

@pytest.fixture
def input_queue():
    return QueueManager()

@pytest.fixture
def message_queue():
    return QueueManager()

@pytest.fixture
def ui(input_queue, message_queue):
    app = AppuUI(input_queue, message_queue)
    app.app = MagicMock() # Mock prompt_toolkit App
    return app

@pytest.mark.asyncio
async def test_ui_display_intervention(ui):
    """
    Verify display_message updates UI state for intervention.
    """
    payload = {
        "prompt": "Allow?",
        "options": ["y", "n"],
        "pattern": "CHOICE",
        "ticket_id": "tic-1"
    }
    msg = Message(topic="ui.intervene", payload=payload)
    
    await ui.display_message(msg)
    
    assert ui.pending_intervention["ticket_id"] == "tic-1"
    assert "Allow?" in ui.status_text
    assert "1. y" in ui.status_text
    ui.app.invalidate.assert_called()

@pytest.mark.asyncio
async def test_ui_submit_response(ui, message_queue):
    """
    Verify submit_input sends ui.response when intervention is pending.
    """
    # Setup state
    ui.pending_intervention = {"ticket_id": "tic-2"}
    
    await ui.submit_input("y")
    
    # Check Queue
    msg = await message_queue.get()
    assert msg.topic == "ui.response"
    assert msg.payload['ticket_id'] == "tic-2"
    assert msg.payload['value'] == "y"
    
    # Check Reset
    assert ui.pending_intervention is None
    assert ui.status_text == "appu > "

@pytest.mark.asyncio
async def test_ui_submit_command(ui, input_queue):
    """
    Verify submit_input sends user.input when no intervention.
    """
    await ui.submit_input("hello")
    
    msg = await input_queue.get()
    assert msg.topic == "input.raw"
    assert msg.payload == "hello"

@pytest.mark.asyncio
async def test_ui_submit_exit_command(ui, message_queue):
    """
    Verify submit_input sends system.exit when !exit is typed.
    """
    await ui.submit_input("!exit")
    
    msg = await message_queue.get()
    assert msg.topic == "system.exit"
    assert msg.payload is None
    
    # Verify prompt_toolkit app exit was triggered
    ui.app.exit.assert_called_once()
