# server.py
# Run this server first: python server.py
# It exposes 10 tools via MCP over HTTP at http://127.0.0.1:8000/mcp
# Added logging to track tool calls and server activity

from fastmcp import FastMCP
import json
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

mcp = FastMCP("Demo MCP Server")

# Hardcoded data to mimic a DB
USERS_DB = {
    1: {"name": "Alice Smith", "email": "alice@example.com", "age": 30},
    2: {"name": "Bob Johnson", "email": "bob@company.org", "age": 25},
    3: {"name": "Charlie Brown", "email": "charlie@personal.net", "age": 35},
}

WEATHER_DB = {
    "London": "Sunny, 20°C",
    "New York": "Rainy, 15°C",
    "Tokyo": "Cloudy, 25°C",
    "Paris": "Partly cloudy, 18°C",
}


PRODUCTS_DB = {
    101: {"name": "Laptop Pro", "category": "Electronics", "price": 1200.00, "stock": 50},
    102: {"name": "Smartphone X", "category": "Electronics", "price": 800.00, "stock": 100},
    103: {"name": "Running Shoes", "category": "Apparel", "price": 120.00, "stock": 200},
    104: {"name": "Coffee Maker", "category": "Appliances", "price": 150.00, "stock": 30},
    105: {"name": "T-Shirt Basic", "category": "Apparel", "price": 25.00, "stock": 500},
    106: {"name": "Blender", "category": "Appliances", "price": 80.00, "stock": 75},
}

@mcp.tool
def add_numbers(a: int, b: int) -> int:
    """Add two integers together."""
    logger.info(f"Tool 'add_numbers' called with args: a={a}, b={b}")
    result = a + b
    logger.info(f"Tool 'add_numbers' returning: {result}")
    return result

@mcp.tool
def multiply_numbers(a: float, b: float) -> float:
    """Multiply two floating-point numbers."""
    logger.info(f"Tool 'multiply_numbers' called with args: a={a}, b={b}")
    result = a * b
    logger.info(f"Tool 'multiply_numbers' returning: {result}")
    return result

@mcp.tool
def get_weather(city: str) -> str:
    """Get the current weather for a given city (hardcoded simulation)."""
    logger.info(f"Tool 'get_weather' called with args: city={city}")
    result = WEATHER_DB.get(city, f"Weather data not available for {city}")
    logger.info(f"Tool 'get_weather' returning: {result}")
    return result

@mcp.tool
def get_user_data(user_id: int) -> str:
    """Retrieve user data from the simulated database by user ID."""
    logger.info(f"Tool 'get_user_data' called with args: user_id={user_id}")
    user = USERS_DB.get(user_id)
    result = json.dumps(user) if user else json.dumps({"error": "User not found"})
    logger.info(f"Tool 'get_user_data' returning: {result}")
    return result

@mcp.tool
def subtract_numbers(a: int, b: int) -> int:
    """Subtract the second integer from the first."""
    logger.info(f"Tool 'subtract_numbers' called with args: a={a}, b={b}")
    result = a - b
    logger.info(f"Tool 'subtract_numbers' returning: {result}")
    return result

@mcp.tool
def get_all_users() -> str:
    """Retrieve all user data from the simulated database."""
    logger.info("Tool 'get_all_users' called with no args")
    result = json.dumps(USERS_DB)
    logger.info(f"Tool 'get_all_users' returning: {result}")
    return result

@mcp.tool
def get_user_email_domain(user_id: int) -> str:
    """Retrieve the email domain for a given user ID from the simulated database."""
    logger.info(f"Tool 'get_user_email_domain' called with args: user_id={user_id}")
    user = USERS_DB.get(user_id)
    result = user["email"].split("@")[-1] if user else json.dumps({"error": "User not found"})
    logger.info(f"Tool 'get_user_email_domain' returning: {result}")
    return result

@mcp.tool
def get_product_by_id(product_id: int) -> str:
    """Retrieve product details from the simulated database by product ID."""
    logger.info(f"Tool 'get_product_by_id' called with args: product_id={product_id}")
    product = PRODUCTS_DB.get(product_id)
    result = json.dumps(product) if product else json.dumps({"error": "Product not found"})
    logger.info(f"Tool 'get_product_by_id' returning: {result}")
    return result

@mcp.tool
def get_products_by_category(category: str) -> str:
    """Retrieve all products in a given category from the simulated database."""
    logger.info(f"Tool 'get_products_by_category' called with args: category={category}")
    products = [product for product in PRODUCTS_DB.values() if product["category"].lower() == category.lower()]
    result = json.dumps(products if products else {"error": f"No products found in category {category}"})
    logger.info(f"Tool 'get_products_by_category' returning: {result}")
    return result

@mcp.tool
def get_average_price_by_category(category: str) -> str:
    """Calculate the average price of products in a given category from the simulated database."""
    logger.info(f"Tool 'get_average_price_by_category' called with args: category={category}")
    products = [product for product in PRODUCTS_DB.values() if product["category"].lower() == category.lower()]
    if not products:
        result = json.dumps({"error": f"No products found in category {category}"})
    else:
        avg_price = sum(product["price"] for product in products) / len(products)
        result = json.dumps({"average_price": round(avg_price, 2)})
    logger.info(f"Tool 'get_average_price_by_category' returning: {result}")
    return result

if __name__ == "__main__":
    logger.info("Starting MCP server at http://127.0.0.1:8000/mcp")
    mcp.run(transport="http", host="127.0.0.1", port=8000, path="/mcp")