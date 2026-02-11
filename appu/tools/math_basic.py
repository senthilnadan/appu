async def add(a: float, b: float) -> float:
    """Adds two numbers."""
    return a + b

async def sub(a: float, b: float) -> float:
    """Subtracts the second number from the first."""
    return a - b

async def mul(a: float, b: float) -> float:
    """Multiplies two numbers."""
    return a * b

async def div(a: float, b: float) -> float:
    """Divides the first number by the second. Raises ValueError if b is 0."""
    if b == 0:
        raise ValueError("Division by zero")
    return a / b
