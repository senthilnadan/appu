from dataclasses import dataclass, field
from typing import Type, Any, Dict, List, Callable

@dataclass
class AgentSpec:
    """
    Specification for creating an Agent instance.
    """
    agent_class: Type[Any]
    config: Dict[str, Any]
    description: str = ""
    native_tools: List[Callable] = field(default_factory=list)
