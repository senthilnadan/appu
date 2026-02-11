import asyncio
import inspect
from typing import Any
from appu.agent.spec import AgentSpec

class SidecarFactory:
    """
    Factory responsible for "spinning up" the Agent loop with injected dependencies.
    """
    def __init__(self, adapter: Any):
        self.adapter = adapter

from appu.utils.schema_converter import convert_native_to_lc

class CompositeToolHandler:
    def __init__(self, native_tools, adapter):
        self.native_map = {t.__name__: t for t in native_tools}
        self.adapter = adapter
    
    async def __call__(self, name: str, params: dict) -> Any:
        # A. Check Native Tools first
        if name in self.native_map:
            tool = self.native_map[name]
            if inspect.iscoroutinefunction(tool):
                return await tool(**params)
            else:
                return tool(**params)
        
        # B. Fallback to Bridge
        bridge_tool_handler = getattr(self.adapter, "call_tool", None)
        if not bridge_tool_handler and callable(self.adapter):
             bridge_tool_handler = self.adapter

        if bridge_tool_handler:
            return await bridge_tool_handler(name, params)
        
        raise ValueError(f"Tool '{name}' not found (No native tool and no bridge handler)")

    async def get_langchain_tools(self) -> list:
        """
        Returns a combined list of Native + Bridge tools as LangChain StructuredTools.
        """
        tools = []
        
        # 1. Native Tools
        for _, func in self.native_map.items():
            tools.append(convert_native_to_lc(func))
            
        # 2. Bridge Tools (via Adapter)
        if hasattr(self.adapter, "get_tools"):
            bridge_tools = await self.adapter.get_tools()
            tools.extend(bridge_tools)
            
        return tools

class SidecarFactory:
    """
    Factory responsible for "spinning up" the Agent loop with injected dependencies.
    """
    def __init__(self, adapter: Any):
        self.adapter = adapter

    async def create_and_run(self, spec: AgentSpec, command: str):
        """
        Instantiates the agent from the spec and runs it with the injected HITLBridge.
        """
        # 1. Instantiate Agent
        agent = spec.agent_class(**spec.config)
        
        # 2. Create Composite Tool Handler
        tool_handler = CompositeToolHandler(spec.native_tools, self.adapter)

        # 3. Run Agent Task
        if hasattr(agent, "run_task"):
            await agent.run_task(command, tool_handler=tool_handler)
        else:
             print(f"[FACTORY ERROR] Agent class {spec.agent_class} has no run_task method")
