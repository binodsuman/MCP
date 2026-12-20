
from fastmcp import FastMCP

# Initialize Calculator MCP Server
mcp = FastMCP("Calculator MCP Server")


@mcp.tool
def add_numbers(a: int, b: int) -> int:
    """Add two numbers."""

    print(f"CALCULATOR MCP: add_numbers() called with a={a}, b={b}")

    result = a + b

    print(f"CALCULATOR MCP: add_numbers() returned {result}")

    return result


# Start MCP Server
if __name__ == "__main__":

    print("Starting Calculator MCP Server...")
    print("Listening at http://127.0.0.1:8000/mcp")

    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8000,
        path="/mcp"
    )
