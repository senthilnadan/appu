import pytest
from unittest.mock import MagicMock, patch
from appu.resources import ResourceResolver
from langchain_core.language_models import BaseChatModel

def test_register_and_get():
    """
    Verify basic registry functionality.
    """
    resolver = ResourceResolver()
    obj = {"data": 123}
    resolver.register("my_resource", obj)
    
    recovered = resolver.get("my_resource")
    assert recovered == obj
    assert resolver.get("missing") is None

def test_create_llm():
    """
    Verify create_llm instantiates ChatOllama with correct config.
    """
    resolver = ResourceResolver()
    config = {
        "model_name": "test-model",
        "api_base": "http://test-url",
        "temperature": 0.5
    }
    
    with patch("appu.resources.ChatOllama") as MockChatOllama:
        mock_instance = MagicMock(spec=BaseChatModel)
        MockChatOllama.return_value = mock_instance
        
        llm = resolver.create_llm(config)
        
        MockChatOllama.assert_called_with(
            model="test-model",
            base_url="http://test-url",
            temperature=0.5
        )
        assert llm == mock_instance
