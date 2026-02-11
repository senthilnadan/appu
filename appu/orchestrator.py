import asyncio
from typing import List
from appu.transport.queue_manager import QueueManager, Message

class InputOrchestrator:
    def __init__(self, input_queue: QueueManager, out_queue: QueueManager, agent_names: List[str], default_agent: str = "appu"):
        """
        Independent message processor that translates 'input.raw' -> 'user.input'.
        :param input_queue: Source of raw user input (Message.topic is ignored/assumed safe).
        :param out_queue: Destination for 'user.input' commands.
        :param agent_names: List of valid agent names for validation.
        :param default_agent: The fallback agent name.
        """
        self.input_queue = input_queue
        self.out_queue = out_queue
        self.agent_names = agent_names
        self.default_agent = default_agent
        self.running = False
        self.task = None

    async def start(self):
        self.running = True
        self.task = asyncio.create_task(self._loop())

    async def stop(self):
        self.running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass

    async def _loop(self):
        # Simply consume everything from input_queue.
        # It's dedicated to us.
        while self.running:
            try:
                message = await self.input_queue.get()
                # We expect simple raw input, but let's be robust/lazy:
                # If it's a Message object, use payload. If it was just text (unlikely), handle it.
                # The prompt_toolkit UI sends Message(topic="input.raw", payload=text).
                
                asyncio.create_task(self._process_input(message.payload))
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[ORCHESTRATOR ERROR] {e}")
                await asyncio.sleep(0.1)

    async def _process_input(self, text: str):
        text = text.strip()
        if not text:
            return

        # 1. Determine Agent
        agent_id = self.default_agent
        command_body = text
        
        # Check for @mention
        if text.startswith("@"):
            parts = text.split(" ", 1)
            possible_name = parts[0][1:]
            if possible_name in self.agent_names:
                agent_id = possible_name
                command_body = parts[1] if len(parts) > 1 else ""
            else:
                # pass through or handle error?
                pass

        # 2. Check for Background Flag
        background = False
        if command_body.endswith("!background"):
            background = True
            command_body = command_body.replace("!background", "").strip()

        # 3. Emit Structured Message
        payload = {
            "agent_id": agent_id,
            "command": command_body,
            "background": background
        }
        await self.out_queue.put(Message(topic="user.input", payload=payload, priority=1))
