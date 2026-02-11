import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from appu.agent.spec import AgentSpec
from appu.agent.factory import SidecarFactory
from appu.agent.calculator import CalculatorAgent
from appu.tools.math_basic import add, sub, mul, div

@pytest.mark.asyncio
async def test_calculator_agent_native_tools():
    """
    Verifies CalculatorAgent works with SidecarFactory and Native Tools.
    """
    # 1. Setup Spec
    spec = AgentSpec(
        agent_class=CalculatorAgent,
        config={},
        native_tools=[add, sub, mul, div]
    )
    
    # 2. Mock Adapter (Bridge) for emit_log
    mock_adapter = MagicMock()
    mock_adapter.call_tool = AsyncMock(return_value=None) # emit_log returns None
    
    # 3. Factory
    factory = SidecarFactory(adapter=mock_adapter)
    
    # 4. Run "add 10 5"
    await factory.create_and_run(spec, "add 10 5")
    
    # Verify emit_log called with Result: 15.0
    mock_adapter.call_tool.assert_called_with("emit_log", {"text": "Result: 15.0"})

@pytest.mark.asyncio
async def test_calculator_agent_div_zero():
    spec = AgentSpec(
        agent_class=CalculatorAgent,
        config={},
        native_tools=[div]
    )
    mock_adapter = MagicMock()
    mock_adapter.call_tool = AsyncMock()
    factory = SidecarFactory(adapter=mock_adapter)
    
    await factory.create_and_run(spec, "div 10 0")
    
    # Verify error log
    args, _ = mock_adapter.call_tool.call_args
    assert args[0] == "emit_log"
    assert "Division by zero" in args[1]["text"]
