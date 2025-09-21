# First MCP Server and Cilent Code

## How to run

TERMINAL_1
cd /Users/binod/Documents/Binod/MCP/18_Sep

Create .dev file and have entry
MISTRAL_API_KEY=**************************

python3.11 -m venv mcp-env-311
source mcp-env-311/bin/activate
pip install -r requirements.txt
pip install fastmcp mistralai streamlit python-dotenv uvicorn openai
python3.11 server_MCP.py

TERMINAL_2

source mcp-env-311/bin/activate

streamlit run client_MCP.py