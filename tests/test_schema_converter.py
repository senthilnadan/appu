import pytest
from appu.utils.schema_converter import convert_native_to_lc

def test_convert_native_to_lc_with_docstring():
    """
    Verifies that a function with a docstring is correctly converted.
    """
    def sample_func(x: int, y: int) -> int:
        """This is a sample function."""
        return x + y

    tool = convert_native_to_lc(sample_func)
    assert tool.name == "sample_func"
    assert tool.description == "sample_func(x: int, y: int) -> int - This is a sample function." or tool.description == "This is a sample function."
    # LangChain might append signature or just use docstring depending on version/config
    # Checking minimal presence
    assert "sample function" in tool.description

def test_convert_native_to_lc_missing_docstring_raises():
    """
    Verifies that missing docstring raises the expected ValueError from LangChain.
    """
    def no_doc_func(x: int):
        return x
        
    with pytest.raises(ValueError, match="Function must have a docstring"):
        convert_native_to_lc(no_doc_func)
