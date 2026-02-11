from typing import Any, Callable, Dict, List, Optional
from langchain_core.tools import StructuredTool
from pydantic import create_model, BaseModel, Field

import inspect

def convert_native_to_lc(func: Callable) -> StructuredTool:
    """
    Converts a native Python function to a LangChain StructuredTool.
    """
    if inspect.iscoroutinefunction(func):
        return StructuredTool.from_function(
            func=None,
            coroutine=func
        )
    return StructuredTool.from_function(func)

def convert_mcp_to_lc(name: str, description: str, input_schema: Dict[str, Any], func: Callable, args_schema_model: Optional[Any] = None) -> StructuredTool:
    """
    Converts an MCP tool definition to a LangChain StructuredTool.
    
    :param name: Tool name
    :param description: Tool description
    :param input_schema: JSON Schema of input (from MCP list_tools)
    :param func: The async callable to execute
    :param args_schema_model: Optional pre-compiled Pydantic model. If None, we try to generate one.
    """
    
    # Ideally we convert JSON Schema -> Pydantic Model dynamically
    # For MVP, we might rely on the fact that LangChain can accept a dict sometimes, 
    # but StructuredTool usually wants a Pydantic model for 'args_schema'.
    
    if args_schema_model:
        return StructuredTool(
            name=name,
            description=description,
            func=None, # Sync
            coroutine=func, # Async
            args_schema=args_schema_model
        )
        
    # valid_schema = _json_schema_to_pydantic(name, input_schema)
    # For now, let's skip dynamic Pydantic generation to avoid complexity if not strictly needed immediately.
    # We can pass infer_schema=False if we don't have typing, but we do have schema.
    # Let's try to create a dynamic model.
    
    fields = {}
    if input_schema and "properties" in input_schema:
        required = input_schema.get("required", [])
        for prop, details in input_schema["properties"].items():
            t = str
            if details.get("type") == "integer":
                t = int
            elif details.get("type") == "boolean":
                t = bool
            elif details.get("type") == "array":
                t = list
            # ... handle others ...
            
            default = ... if prop in required else None
            fields[prop] = (t, default)
            
    DynamicModel = create_model(f"{name}Schema", **fields)
    
    return StructuredTool(
        name=name,
        description=description,
        func=None, 
        coroutine=func,
        args_schema=DynamicModel
    )
