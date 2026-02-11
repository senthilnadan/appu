import asyncio
import random
from typing import Callable, Any
# No imports from appu.transport or appu.mcp to ensure strict decoupling

class MockAgent:
    def __init__(self, behavior: str = "default"):
        """
        :param behavior: "default" (fast), "intervention" (triggers UI), "slow" (for background tests)
        """
        self.behavior = behavior

    async def run_task(self, command: str, tool_handler: Callable[[str, dict], Any], **kwargs):
        """
        Simulates a background task based on configured behavior.
        :param command: The command to execute.
        :param tool_handler: Injected capability to call tools (Bridge).
        :param kwargs: Additional injected capabilities (e.g., adapter).
        """
        if self.behavior == "slow":
            await asyncio.sleep(3.0)
            await self._emit_log(tool_handler, f"Slow task '{command}' completed.")
            return

        if self.behavior == "intervention":
            await asyncio.sleep(0.5)
            # Trigger Intervention
            prompt = "Allow access to production?"
            options = ["yes", "no"]
            
            result = await tool_handler("ui_intervene", {
                "prompt": prompt,
                "options": options,
                "type": "CONSENT"
            })
            
            await self._emit_log(tool_handler, f"Agent received decision: {result}")
            return
            
        # Default behavior (fast)
        await asyncio.sleep(0.1)
        await self._emit_log(tool_handler, f"Task '{command}' completed successfully.")

    async def _emit_log(self, tool_handler: Callable[[str, dict], Any], text: str):
         await tool_handler("emit_log", {"text": text})

