from typing import Any, Dict, Optional
from langchain_ollama import ChatOllama
from langchain_core.language_models import BaseChatModel

class ResourceResolver:
    """
    Central registry and factory for shared application resources.
    """
    def __init__(self):
        self._resources: Dict[str, Any] = {}

    def register(self, name: str, resource: Any):
        """Registers a resource instance."""
        self._resources[name] = resource

    def get(self, name: str) -> Optional[Any]:
        """Retrieves a resource instance."""
        return self._resources.get(name)

    def create_llm(self, config: Dict[str, Any]) -> BaseChatModel:
        """
        Creates and registers an LLM instance based on configuration.
        """
        model_name = config.get("model_name", "phi3:latest")
        api_base = config.get("api_base", "http://localhost:11434")
        temperature = config.get("temperature", 0.7)
        
        llm = ChatOllama(
            model=model_name,
            base_url=api_base,
            temperature=temperature
        )
        
        # Auto-register as "main_llm" if not exists, or just return it
        # For now, let's just return it, user can register if they want permanence
        return llm
