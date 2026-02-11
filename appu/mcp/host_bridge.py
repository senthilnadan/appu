import asyncio
import uuid
from typing import Dict, Any, Optional
from appu.transport.queue_manager import QueueManager, Message
from appu.mcp.schema import InterventionParams

class MCPHostBridge:
    def __init__(self, queue_manager: QueueManager):
        """
        :param queue_manager: Used to SEND messages (e.g. ui.intervene)
        """
        self.queue_manager = queue_manager
        self.queue = QueueManager() # Internal "mailbox" for incoming messages
        self.pending_futures: Dict[str, asyncio.Future] = {}
        self.consumer_task: Optional[asyncio.Task] = None

    async def list_tools(self) -> list[dict]:
        """
        Lists available tools and their schemas.
        """
        return [
            {
                "name": "ask_user_for_text",
                "description": "Use this when you need a custom string or more information from the human.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "prompt": {"type": "string"},
                        "placeholder": {"type": "string"}
                    },
                    "required": ["prompt"]
                }
            },
            {
                "name": "ask_user_for_choice",
                "description": "Use this when the human must select from a specific list of valid options.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "prompt": {"type": "string"},
                        "options": {
                            "type": "array",
                            "items": {"type": "string"}
                        }
                    },
                    "required": ["prompt", "options"]
                }
            },
            {
                "name": "ask_user_for_consent",
                "description": "Use this for critical 'Yes/No' confirmations (e.g., security or production access).",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "prompt": {"type": "string"}
                    },
                    "required": ["prompt"]
                }
            },
            {
                "name": "ask_user_for_rating",
                "description": "Use this to get a numeric rating or value within a range.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "prompt": {"type": "string"},
                        "min_value": {"type": "integer"},
                        "max_value": {"type": "integer"}
                    },
                    "required": ["prompt"]
                }
            },
            {
                "name": "emit_log",
                "description": "Log a message to the system.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string"}
                    },
                    "required": ["text"]
                }
            }
        ]

    async def call_tool(self, name: str, params: dict) -> Any:
        """
        The facade that agents see. 
        It converts the tool call into an async queue message and waits for the UI to respond.
        """
        if name == "ui_intervene":
            return await self._handle_intervention(params)
        elif name == "ask_user_for_text":
            return await self._handle_intervention({**params, "pattern": "TEXT"})
        elif name == "ask_user_for_choice":
            return await self._handle_intervention({**params, "pattern": "CHOICE"})
        elif name == "ask_user_for_consent":
            return await self._handle_intervention({**params, "pattern": "CONSENT"})
        elif name == "ask_user_for_rating":
            return await self._handle_intervention({**params, "pattern": "RATING"})
        elif name == "emit_log":
            return await self._handle_log(params)
        raise ValueError(f"Tool {name} not found")

    async def _handle_log(self, params: dict):
        text = params.get("text", "")
        # Map to legacy topic 'agent.completion' for UI display
        msg = Message(topic="agent.completion", payload=text, priority=1)
        await self.queue_manager.put(msg)
        return "logged"

    async def _handle_intervention(self, params: dict) -> Any:
        # Validate schema
        # In a real MCP SDK, this would be auto-validated, but we do explicit here or via Pydantic
        intervention = InterventionParams(**params)
        
        # Ensure ticket_id exists
        if not intervention.ticket_id:
            intervention.ticket_id = f"tic-{uuid.uuid4().hex[:8]}"

        # Create Future
        future = asyncio.get_running_loop().create_future()
        self.pending_futures[intervention.ticket_id] = future

        # Send to UI
        # We assume priority 0 (high) for interventions
        payload = intervention.model_dump()
        msg = Message(topic="ui.intervene", payload=payload, priority=0)
        await self.queue_manager.put(msg)

        # Wait for resolution
        try:
            result = await future
            return result
        finally:
            if intervention.ticket_id in self.pending_futures:
                del self.pending_futures[intervention.ticket_id]

    def start(self):
        """Starts the bridge consumer loop."""
        self.consumer_task = asyncio.create_task(self._consumer_loop())

    async def stop(self):
        """Stops the bridge consumer loop."""
        if self.consumer_task:
            self.consumer_task.cancel()
            try:
                await self.consumer_task
            except asyncio.CancelledError:
                pass

    async def _consumer_loop(self):
        """
        Consumes messages from internal queue (e.g. ui.response)
        """
        while True:
            try:
                message = await self.queue.get()
                if message.topic == "ui.response":
                     ticket_id = message.payload.get('ticket_id')
                     value = message.payload.get('value')
                     await self.resolve_ticket(ticket_id, value)
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[BRIDGE ERROR] {e}")

    async def resolve_ticket(self, ticket_id: str, value: Any):
        """
        Called by the Queue/UI handler when user provides input.
        """
        if ticket_id in self.pending_futures:
            future = self.pending_futures[ticket_id]
            if not future.done():
                future.set_result(value)
        else:
            pass
