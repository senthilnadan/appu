from typing import List, Any
from appu.mcp.host_bridge import MCPHostBridge
from appu.utils.schema_converter import convert_mcp_to_lc

class LangChainMCPAdapter:
    def __init__(self, host_bridge: MCPHostBridge):
        self.host_bridge = host_bridge

    async def get_tools(self) -> List[Any]:
        """
        Converts MCP tools to LangChain StructuredTool objects.
        Returns a list of tools tailored for a LangChain agent.
        """
        mcp_tools = await self.host_bridge.list_tools()
        langchain_tools = []
        
        for tool_def in mcp_tools:
            name = tool_def["name"]
            
            # Wrap call_tool to match signature (param_dict) -> Any
            # But StructuredTool passes args matching the pydantic model (kwargs)
            # So we need a wrapper that takes **kwargs
            
            async def wrapper(**kwargs):
                return await self.call_tool(name, kwargs)

            lc_tool = convert_mcp_to_lc(
                name=name,
                description=tool_def["description"],
                input_schema=tool_def.get("inputSchema"),
                func=wrapper
            )
            langchain_tools.append(lc_tool)
            
        return langchain_tools

    async def call_tool(self, name: str, params: dict) -> Any:
        """
        Wraps the bridge's call_tool method.
        """
        return await self.host_bridge.call_tool(name, params)
