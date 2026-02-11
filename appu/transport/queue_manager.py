import asyncio
from dataclasses import dataclass
from typing import Any, Optional
from itertools import count

@dataclass
class Message:
    topic: str  # e.g., "ui.intervene", "agent.log", "system.command"
    payload: Any
    priority: int = 1  # Lower is higher priority (0 = urgent)

class QueueManager:
    """
    Manages the thread-safe communication between UI and Agents.
    Uses asyncio.Queue as the underlying mechanism.
    """
    def __init__(self):
        self._queue = asyncio.PriorityQueue()
        self._counter = count()

    async def put(self, message: Message):
        # Use counter to break ties in priority, avoiding Message comparison
        await self._queue.put((message.priority, next(self._counter), message))

    async def get(self) -> Message:
        """Get the next highest priority message."""
        _, _, message = await self._queue.get()
        return message

    def put_nowait(self, message: Message):
        """Non-blocking put (safe for synchronous callbacks)."""
        self._queue.put_nowait((message.priority, next(self._counter), message))
