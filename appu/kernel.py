import asyncio
from typing import Optional, Dict, List, Any
from appu.transport.queue_manager import QueueManager
from appu.transport.queue_manager import QueueManager
# from appu.ui.appu_ui import AppuUI  <-- Removed
# from appu.mcp.host_bridge import MCPHostBridge <-- Removed
from appu.agent.spec import AgentSpec
from appu.agent.factory import SidecarFactory

class AppuKernel:
    def __init__(self, 
                 queue_manager: QueueManager, 
                 registry: Dict[str, AgentSpec],
                 adapter: Any = None): 
        self.queue_manager = queue_manager
        self.registry = registry
        self.adapter = adapter
        self.factory = SidecarFactory(adapter)
        self.router_task: Optional[asyncio.Task] = None
        self.subscriptions: Dict[str, List[QueueManager]] = {}

    def subscribe(self, topic: str, queue: QueueManager):
        """Subscribe a queue to a topic."""
        if topic not in self.subscriptions:
            self.subscriptions[topic] = []
        self.subscriptions[topic].append(queue)

    def start(self):
        """Starts the central router loop as a background task."""
        self.router_task = asyncio.create_task(self._router_loop())

    async def stop(self):
        """Stops the router loop."""
        if self.router_task:
            self.router_task.cancel()
            try:
                await self.router_task
            except asyncio.CancelledError:
                pass

    async def _router_loop(self):
        # ...
        while True:
            try:
                # AC-2.1 Validation: The Router is the ONLY component reading the queue.
                message = await self.queue_manager.get()
                
                # 1. Global Broadcast (Pure Router)
                # Any component can subscribe to ANY topic
                subscribers = self.subscriptions.get(message.topic, [])
                for queue in subscribers:
                    await queue.put(message)

                # 2. Internal Handling (Kernel Responsibilities)
                if message.topic == "user.input":
                    # Execute Agent command
                    payload = message.payload
                    agent_id = payload.get("agent_id")
                    command = payload.get("command")
                    
                    spec = self.registry.get(agent_id)
                    if spec:
                         # Factory spins up the loop with injected deps
                         asyncio.create_task(self.factory.create_and_run(spec, command))
                    else:
                         print(f"[KERNEL ERROR] Agent '{agent_id}' not found")
                
                elif message.topic == "system.exit":
                    # Handle shutdown
                    break
                    
                # Note: "input.raw" is deprecated and ignored if no subscribers
                        
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[KERNEL ERROR] {e}")
