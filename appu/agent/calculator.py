import asyncio
from typing import Callable, Any

class CalculatorAgent:
    def __init__(self):
        pass

    async def run_task(self, command: str, tool_handler: Callable[[str, dict], Any], **kwargs):
        """
        Parses commands like "add 10 5" or "div 10 2" and calls tools.
        """
        try:
            parts = command.split()
            if len(parts) != 3:
                await self._emit_log(tool_handler, f"Invalid format: '{command}'. Use 'op a b' (e.g. 'add 10 5')")
                return

            op_name = parts[0].lower()
            try:
                a = float(parts[1])
                b = float(parts[2])
            except ValueError:
                await self._emit_log(tool_handler, f"Invalid numbers in: '{command}'")
                return
            
            # Map op to tool name
            # We assume native tools are named 'add', 'sub', 'mul', 'div'
            # Check if valid op
            if op_name not in ["add", "sub", "mul", "div"]:
                 await self._emit_log(tool_handler, f"Unknown operator: '{op_name}'")
                 return

            # Call the tool (native or otherwise)
            # The Factory ensures this call routes to the native function if present
            result = await tool_handler(op_name, {"a": a, "b": b})
            
            await self._emit_log(tool_handler, f"Result: {result}")

        except Exception as e:
            await self._emit_log(tool_handler, f"Error calculating '{command}': {str(e)}")

    async def _emit_log(self, tool_handler, text: str):
        # We assume 'emit_log' is available (via Bridge or mock)
        # If running purely native without bridge, this might fail if not in native_tools?
        # But SidecarFactory falls back to adapter.
        # For this demo, let's assume adapter has emit_log or we mock it.
        # If strictly native, we should probably print? But we want to use the UI.
        try:
            await tool_handler("emit_log", {"text": text})
        except Exception as e:
            print(f"[CalcAgent Fallback Log] {text}")

