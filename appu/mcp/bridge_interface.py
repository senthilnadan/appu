from typing import Protocol, Any, Dict

class HITLBridge(Protocol):
    async def call_tool(self, name: str, params: dict) -> Any:
        ...

    async def list_tools(self) -> list[dict]:
        ...
