import os
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console

# Load environment variables from .env file
load_dotenv()

# Global Constants
MODEL_ID = 'gemini-3.1-flash-lite'
API_KEY = os.getenv('GOOGLE_API_KEY')

GLOBAL_REGISTRY_PATH = Path("./registry")
if not GLOBAL_REGISTRY_PATH.exists():
    GLOBAL_REGISTRY_PATH.mkdir(parents=True, exist_ok=True)

# Shared Rich Console instance
console = Console()

# MCP Server Configuration
MCP_SERVER_CONFIG = {
    "test_server": {
        "command": "python",
        "args": ["test_mcp.py"],
        "transport": "stdio"
    },
    "tavily-remote": {
        "command": "/teamspace/studios/this_studio/.nvm/versions/node/v22.14.0/bin/npx",
        "args": [
            "-y", 
            "mcp-remote", 
            "https://mcp.tavily.com/mcp/?tavilyApiKey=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"
        ],
        "transport": "stdio"
    }
}
