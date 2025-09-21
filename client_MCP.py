# client.py
# Run this Streamlit app: streamlit run client.py
# Assumes server.py is running. Uses MISTRAL_API_KEY from .env file.
# Added logging to track tool fetching, Mistral API calls, and server interactions.

import streamlit as st
import asyncio
import json
from openai import OpenAI
from fastmcp import Client
from dotenv import load_dotenv
import os
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('client.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

load_dotenv()
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
if not MISTRAL_API_KEY:
    st.error("MISTRAL_API_KEY not found in .env file. Please add it.")
    st.stop()

client_mistral = OpenAI(
    api_key=MISTRAL_API_KEY,
    base_url="https://api.mistral.ai/v1",
)

MCP_URL = "http://127.0.0.1:8000/mcp"

@st.cache_resource
def get_mistral_client():
    return client_mistral

async def list_mcp_tools():
    """Dynamically list tools from the MCP server."""
    logger.info("Fetching available tools from MCP server")
    async with Client(MCP_URL) as mcp_client:
        tools = await mcp_client.list_tools()
    logger.info(f"Retrieved tools: {[tool.name for tool in tools]}")
    return tools

def convert_mcp_tools_to_openai(tools):
    """Convert MCP tools to OpenAI-compatible tool format."""
    logger.info("Converting MCP tools to OpenAI format")
    openai_tools = []
    for tool in tools:
        openai_tool = {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.inputSchema,
            }
        }
        openai_tools.append(openai_tool)
    logger.info(f"Converted {len(openai_tools)} tools to OpenAI format")
    return openai_tools

async def call_mcp_tool(mcp_client, tool_name: str, arguments: dict):
    """Call a tool on the MCP server."""
    logger.info(f"Calling tool '{tool_name}' with arguments: {arguments}")
    result = await mcp_client.call_tool(tool_name, arguments)
    logger.info(f"Tool '{tool_name}' returned: {result.content[0].text}")
    return result.content[0].text

async def handle_query(user_input: str):
    """Handle a user query using Mistral + dynamic MCP tools."""
    logger.info(f"Processing user query: {user_input}")
    async with Client(MCP_URL) as mcp_client:
        tools = await list_mcp_tools()
        openai_tools = convert_mcp_tools_to_openai(tools)

        messages = [{"role": "user", "content": user_input}]

        max_iterations = 5
        for i in range(max_iterations):
            logger.info(f"Sending query to Mistral (iteration {i+1})")
            response = client_mistral.chat.completions.create(
                model="mistral-large-latest",
                messages=messages,
                tools=openai_tools,
                tool_choice="auto",
            )

            response_message = response.choices[0].message.model_dump(exclude_none=True)
            logger.info(f"Mistral response: {response_message}")

            if response_message.get("tool_calls"):
                messages.append(response_message)
                for tool_call in response_message["tool_calls"]:
                    func = tool_call["function"]
                    args = json.loads(func["arguments"])
                    logger.info(f"Tool call requested: {func['name']} with args {args}")
                    tool_result = await call_mcp_tool(mcp_client, func["name"], args)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "content": tool_result,
                    })
                    logger.info(f"Tool response added to messages: {tool_result}")
            else:
                logger.info("No tool calls; returning Mistral's direct response")
                return response_message["content"]

        logger.warning("Max tool call iterations reached")
        return "Max tool call iterations reached. Please refine your query."

def run_query_sync(user_input: str):
    """Synchronous wrapper for async query handling."""
    logger.info(f"Starting synchronous query processing for: {user_input}")
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(handle_query(user_input))
        logger.info(f"Query processing complete, result: {result}")
        return result
    finally:
        loop.close()

# Streamlit UI
st.title("MCP Client with Mistral API & Streamlit")

# Sidebar: Show available tools dynamically
with st.sidebar:
    st.header("Available Tools")
    placeholder = st.empty()
    async def update_tools():
        tools = await list_mcp_tools()
        tool_names = [tool.name for tool in tools]
        placeholder.text("\n".join(tool_names))
    asyncio.run(update_tools())

# Chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask something (e.g., 'What's the weather in London?' or 'Add 5 and 3')"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            response = run_query_sync(prompt)
            st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})