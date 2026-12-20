
import json
from fastmcp import FastMCP

# Initialize Information MCP Server
mcp = FastMCP("Information MCP Server")


# Sample Data
USERS_DB = {
    1: {"name": "Alice", "email": "alice@example.com"},
    2: {"name": "Bob", "email": "bob@example.com"}
}

WEATHER_DB = {
    "London": "Sunny, 20°C",
    "Tokyo": "Cloudy, 25°C",
    "Paris": "Rainy, 18°C"
}


@mcp.tool
def get_weather(city: str) -> str:
    """Get weather for a city."""

    print(f"INFORMATION MCP: get_weather() called with city={city}")

    result = WEATHER_DB.get(city, "Weather not available")

    print(f"INFORMATION MCP: get_weather() returned {result}")

    return result


@mcp.tool
def get_user_data(user_id: int) -> str:
    """Get user details using user ID."""

    print(f"INFORMATION MCP: get_user_data() called with user_id={user_id}")

    result = json.dumps(
        USERS_DB.get(user_id, {"error": "User not found"})
    )

    print(f"INFORMATION MCP: get_user_data() returned {result}")

    return result


# Start MCP Server
if __name__ == "__main__":

    print("Starting Information MCP Server...")
    print("Listening at http://127.0.0.1:8001/mcp")

    mcp.run(
        transport="http",
        host="127.0.0.1",
        port=8001,
        path="/mcp"
    )
