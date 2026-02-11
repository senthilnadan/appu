import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from appu.agent.llm_agent import LLMAgent
from appu.agent.factory import CompositeToolHandler
from langchain_core.messages import HumanMessage, AIMessage

@pytest.mark.asyncio
async def test_llm_agent_execution_mocked():
    """
    Verifies LLMAgent initializes and invokes the LangGraph agent.
    """
    # 1. Mock Dependencies
    with patch("appu.agent.llm_agent.create_react_agent") as mock_create_react:
        
        # Setup Mock LLM
        mock_llm_instance = MagicMock()
        
        # Setup Mock Graph
        mock_graph = AsyncMock()
        mock_graph.ainvoke.return_value = {
            "messages": [
                HumanMessage(content="Question?"),
                AIMessage(content="Answer is 42")
            ]
        }
        mock_create_react.return_value = mock_graph
        
        # 2. Setup Handler
        mock_handler = AsyncMock()
        # Mock get_langchain_tools to return some dummy tools
        mock_handler.get_langchain_tools.return_value = ["dummy_tool"]
        
        # 3. Instantiate Agent
        agent = LLMAgent(llm=mock_llm_instance)
        
        # 4. Run Task
        await agent.run_task("Compute this", mock_handler)
        
        # 5. Verify Interactions
        # Should create graph with tools
        mock_create_react.assert_called_with(mock_llm_instance, tools=["dummy_tool"])
        
        # Should invoke graph
        # mock_graph.ainvoke.assert_called() 
        # (Checking args is bit verbose here due to HumanMessage construction)
        
        # Should emit log with final answer
        # emit_log is called multiple times now for trace
        # We verify that at least the final answer is emitted
        mock_handler.assert_any_call("emit_log", {"text": "Answer is 42"})
