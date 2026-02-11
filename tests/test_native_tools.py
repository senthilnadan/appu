import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from appu.agent.spec import AgentSpec
from appu.agent.factory import SidecarFactory
from appu.agent.mock_agent import MockAgent

@pytest.mark.asyncio
async def test_native_tool_execution():
    """
    Verify that SidecarFactory merges native_tools and prefers them over bridge.
    """
    # 1. Define a native tool
    async def my_native_tool(arg: str):
        return f"native_{arg}"
    
    # 2. Create Spec with native tool
    spec = AgentSpec(
        agent_class=MockAgent,
        config={"behavior": "default"},
        native_tools=[my_native_tool]
    )
    
    # 3. Mock Adapter (Bridge)
    mock_adapter = MagicMock()
    mock_adapter.call_tool = AsyncMock(return_value="bridge_result")
    
    # 4. Factory
    factory = SidecarFactory(adapter=mock_adapter)
    
    # 5. Create AgentSpy to capture the injected handler
    # We'll use MockAgent but we want to intercept the handler passed to run_task
    # Or we can just run it and let MockAgent call it if we configure it right.
    # Simpler: MockAgent calls 'emit_log' by default. Let's inspect the `tool_handler` passed.
    
    capture = {}
    
    # Subclass or mock agent class to capture handler
    class SpyAgent:
        def __init__(self, **kwargs): pass
        async def run_task(self, command, tool_handler, **kwargs):
            capture["handler"] = tool_handler
            
    spec.agent_class = SpyAgent
    
    # 6. Run
    await factory.create_and_run(spec, "test_cmd")
    
    handler = capture["handler"]
    
    # 7. Test Native Tool
    res = await handler("my_native_tool", {"arg": "foo"})
    assert res == "native_foo"
    
    # 8. Test Bridge Tool (Fallback)
    res_bridge = await handler("some_remote_tool", {"x": 1})
    assert res_bridge == "bridge_result"
    mock_adapter.call_tool.assert_called_with("some_remote_tool", {"x": 1})
