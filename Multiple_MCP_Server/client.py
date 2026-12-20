
import streamlit as st
import asyncio
import os
import json

from dotenv import load_dotenv
from openai import OpenAI
from fastmcp import Client


# ============================================================
# 1. INITIALIZATION
# ============================================================

load_dotenv()

# Groq client
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

MODEL = "openai/gpt-oss-120b"

# For next demo to simplying multple MCP servers, we will load the MCP server configuration from a JSON file. This allows us to easily add or remove MCP servers without changing the code.
# Load MCP configuration
#with open("mcp_config.json", "r") as file:
#    MCP_CONFIG = json.load(file)

#MCP_SERVERS = MCP_CONFIG["mcpServers"]

# ============================================================
# MCP SERVER CONFIGURATION
# ============================================================

MCP_CONFIG = {
    "mcpServers": {
        "calculator": {
            "url": "http://127.0.0.1:8000/mcp"
        },
        "information": {
            "url": "http://127.0.0.1:8001/mcp"
        }
    }
}

MCP_SERVERS = MCP_CONFIG["mcpServers"]

# ============================================================
# 2. IN-MEMORY TOOL CACHE
# ============================================================

tool_cache = {}


# ============================================================
# 3. DISCOVER TOOLS FROM ALL MCP SERVERS
# ============================================================

async def get_openai_tools():

    if "tools" not in tool_cache:

        print("CLIENT: Discovering tools from all MCP servers")

        openai_tools = []
        tool_to_server = {}

        # Connect to every configured MCP server
        for server_name, server_config in MCP_SERVERS.items():

            server_url = server_config["url"]

            print(f"CLIENT: Connecting to {server_name}: {server_url}")

            async with Client(server_url) as mcp:

                tools = await mcp.list_tools()

            # Convert discovered MCP tools into OpenAI format
            for tool in tools:

                tool_name = tool.name

                # Tool names must be unique across servers
                if tool_name in tool_to_server:
                    raise ValueError(
                        f"Duplicate tool name detected: {tool_name}"
                    )

                openai_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "description": tool.description or "",
                        "parameters": tool.inputSchema
                    }
                })

                # Maintain internal tool-to-server mapping
                tool_to_server[tool_name] = server_name

                print(
                    f"CLIENT: Discovered {tool_name} "
                    f"from {server_name}"
                )

        # Cache both structures
        tool_cache["tools"] = openai_tools
        tool_cache["tool_to_server"] = tool_to_server

        print("\nCLIENT: All tools discovered")

        for tool_name, server_name in tool_to_server.items():
            print(f"  {tool_name} --> {server_name}")

    return tool_cache["tools"]


# ============================================================
# 4. HANDLE USER QUERY
# ============================================================

async def handle_query(query):

    # Get tools from all MCP servers
    openai_tools = await get_openai_tools()

    # --------------------------------------------------------
    # STEP 1: SEND USER QUERY AND ALL TOOLS TO GROQ
    # --------------------------------------------------------

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": query}
        ],
        tools=openai_tools,
        tool_choice="auto",
        parallel_tool_calls=False
    )

    msg = response.choices[0].message

    # --------------------------------------------------------
    # STEP 2: CHECK WHETHER GROQ REQUESTED A TOOL
    # --------------------------------------------------------

    if msg.tool_calls:

        call = msg.tool_calls[0]

        tool_name = call.function.name

        arguments = json.loads(
            call.function.arguments
        )

        print("\nCLIENT: Groq requested tool:", tool_name)
        print("CLIENT: Tool arguments:", arguments)

        # ----------------------------------------------------
        # STEP 3: IDENTIFY WHICH MCP SERVER OWNS THIS TOOL
        # ----------------------------------------------------

        server_name = tool_cache["tool_to_server"][tool_name]

        server_url = MCP_SERVERS[server_name]["url"]

        print("CLIENT: Selected MCP Server:", server_name)

        # ----------------------------------------------------
        # STEP 4: CONNECT TO THE SELECTED MCP SERVER
        # ----------------------------------------------------

        async with Client(server_url) as mcp:

            result = await mcp.call_tool(
                tool_name,
                arguments
            )

        # Check MCP execution error
        if getattr(result, "is_error", False):
            return f"MCP tool execution failed: {result.content}"

        # Extract tool response
        tool_result = "\n".join(
            item.text
            for item in result.content
            if hasattr(item, "text")
        )

        print("CLIENT: MCP returned:", tool_result)

        # ----------------------------------------------------
        # STEP 5: SEND TOOL RESULT BACK TO GROQ
        # ----------------------------------------------------

        messages = [
            {
                "role": "user",
                "content": query
            },

            # Original assistant tool-call message
            msg.model_dump(exclude_none=True),

            # Selected MCP server's execution result
            {
                "role": "tool",
                "tool_call_id": call.id,
                "content": tool_result
            }
        ]

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages
        )

        return response.choices[0].message.content

    # --------------------------------------------------------
    # STEP 6: NO TOOL REQUESTED
    # --------------------------------------------------------

    return msg.content


# ============================================================
# 5. STREAMLIT USER INTERFACE
# ============================================================

st.title("Multi-MCP Client with Groq")


# ------------------------------------------------------------
# Display tools from all MCP servers in sidebar
# ------------------------------------------------------------

with st.sidebar:

    st.header("Connected MCP Servers")

    for server_name, server_config in MCP_SERVERS.items():

        st.write(f"**{server_name}**")
        st.caption(server_config["url"])

    st.divider()

    st.header("Available MCP Tools")

    openai_tools = asyncio.run(get_openai_tools())

    for tool in openai_tools:

        tool_name = tool["function"]["name"]

        server_name = tool_cache["tool_to_server"][tool_name]

        st.write(f"**{tool_name}**")
        st.caption(f"MCP Server: {server_name}")


# ------------------------------------------------------------
# Initialize chat history
# ------------------------------------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []


# Display previous messages
for message in st.session_state.messages:

    with st.chat_message(message["role"]):
        st.markdown(message["content"])


# ------------------------------------------------------------
# Accept user input
# ------------------------------------------------------------

if prompt := st.chat_input("Ask something..."):

    st.session_state.messages.append(
        {"role": "user", "content": prompt}
    )

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):

        with st.spinner("Thinking..."):

            answer = asyncio.run(handle_query(prompt))

            st.markdown(answer)

    st.session_state.messages.append(
        {"role": "assistant", "content": answer}
    )
