from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.language_models import BaseChatModel

class LLMAgent:
    def __init__(self, llm: BaseChatModel, **kwargs):
        """
        :param llm: A pre-configured LangChain ChatModel (e.g. ChatOllama)
        """
        self.llm = llm

    async def run_task(self, command: str, tool_handler):
        """
        Executes the agent loop using LangGraph.
        """
        # 1. Get Tools
        # The tool_handler is now a CompositeToolHandler with this capability

        system_prompt = "You are a helpful assistant. Use the provided tools for all calculations. You must think step-by-step. However, your final response to the user after all tools are finished must contain ONLY the numeric result"
        #system_prompt = ""

        final_command = system_prompt + "\n\n" + command

        tools = await tool_handler.get_langchain_tools()
        
        # 2. Create Agent (ReAct Graph)
        # We create it per-request effectively to bind the current tools
        agent = create_react_agent(self.llm, tools=tools)
        
        # 3. Run
        inputs = {"messages": [HumanMessage(content=final_command)]}
        # ainvoke runs until completion (or limit)
        result = await agent.ainvoke(inputs)
        
        # 4. Output & Trace
        messages = result["messages"]
        for msg in messages:
            # Log Tool Calls (The "Reasoning" part)
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    await tool_handler("emit_log", {"text": f"[Thought] Calling Tool: {tc['name']} args={tc['args']}"})
            
            # Log Tool Outputs (The "Observation" part)
            if isinstance(msg, ToolMessage):
                await tool_handler("emit_log", {"text": f"[Observation] Tool {msg.name} Output: {msg.content}"})

        # Emit final result
        if messages:
             final_msg = messages[-1]
             # Only emit if it's an AI message and NOT a tool call request (which would be intermediate)
             # But ReAct loop finishes with an AI message usually.
             if isinstance(final_msg, HumanMessage):
                 # Graph weirdness?
                 pass
             elif not final_msg.tool_calls:
                 await tool_handler("emit_log", {"text": final_msg.content})
        else:
             await tool_handler("emit_log", {"text": "[LLM Agent] No response generated."})
