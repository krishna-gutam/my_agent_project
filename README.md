# 🚀 Autonomous AI Coding Agent 

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![LangGraph](https://img.shields.io/badge/LangGraph-State%20Machine-orange)
![Gemini](https://img.shields.io/badge/Gemini-3.1%20Flash%20Lite-0088ff)
![MCP](https://img.shields.io/badge/MCP-Multi--Server%20Ready-success)

A highly modular, asynchronous, and extensible autonomous coding agent. Powered by **LangGraph** for state management, **Google's Gemini** for reasoning, and the **Model Context Protocol (MCP)** for seamless integration with external tools and APIs.

This agent operates safely within the local filesystem, executing commands, reading/writing code, and applying fuzzy-matched diff patches—all while maintaining a strict Human-in-the-Loop (HITL) authorization flow for destructive actions.

## ✨ Key Features

* **🧠 Stateful Agent Workflow:** Utilizes `LangGraph` for robust conversation state management, tool-routing, and memory checkpointing.
* **🔌 MCP Integration:** Dynamically connects to external tools and knowledge bases via `MultiServerMCPClient`, allowing the agent's capabilities to scale without altering core code.
* **🧩 Clean & Modular Architecture:** Designed with separation of concerns. Core LLM logic, tool definitions, state management, and the CLI loop are strictly isolated for maintainability and testing.
* **🛡️ Human-in-the-Loop (HITL):** Built-in safety rails. Any tool that modifies the filesystem or runs system commands requires explicit user approval or allows for feedback-driven rejection.
* **⚡ Asynchronous & Resilient:** Fully `asyncio` compliant with exponential backoff and retry logic powered by `tenacity` to handle API rate limits gracefully.
* **⏪ Time-Travel Debugging:** Includes a custom `/undo` command to rewind the LangGraph state and undo agent actions or user inputs.

## 🏗️ System Architecture

The project follows a standard Python micro-architecture pattern to ensure scalability:

```text
my_agent_project/
├── .env                 # Environment variables (API keys)
├── requirements.txt     # Python dependencies
├── main.py              # Application entry point and async CLI loop
├── config.py            # Global configuration and registry paths
├── core/
│   ├── llm.py           # LLM instantiation and retry-wrapper logic
│   └── utils.py         # Helper functions (sanitization, token counting)
├── tools/
│   ├── file_ops.py      # Filesystem tools (read, write, patch, list)
│   ├── system_ops.py    # Subprocess execution and skill loading
│   └── mcp_manager.py   # Multi-Server MCP initialization
└── agent/
    ├── state.py         # TypedDict defining the LangGraph state
    └── graph.py         # StateGraph nodes, edges, and compilation

```

## 🚀 Getting Started

### Prerequisites

* Python 3.10 or higher
* A valid Google API Key
* Node.js (if utilizing npx-based MCP servers like Tavily)

### Installation

1. **Clone the repository**
```bash
git clone [https://github.com/yourusername/ai-coding-agent.git](https://github.com/yourusername/ai-coding-agent.git)
cd ai-coding-agent

```


2. **Set up a virtual environment**
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows use: .venv\Scripts\activate

```


3. **Install dependencies**
Create a `requirements.txt` file with the following contents, then install:
```text
langgraph
langchain-google-genai
langchain-core
langchain-mcp-adapters
prompt-toolkit
rich
tenacity
rapidfuzz
python-dotenv

```


```bash
pip install -r requirements.txt

```


4. **Configure Environment Variables**
Create a `.env` file in the root directory and add your API key:
```env
GOOGLE_API_KEY=your_api_key_here

```



### Usage

Run the agent via the main CLI entry point:

```bash
python main.py

```

## 🛠️ Interactive CLI Commands

The CLI features a rich terminal interface (powered by `rich` and `prompt_toolkit`). Use the following commands during a session:

* `/hlp` - Show the help menu
* `/mdl [model_name]` - Switch the active LLM model dynamically
* `/tmp [0.0 - 1.0]` - Adjust the LLM's temperature/creativity
* `/sts` - View current session status, token usage, and loaded tools
* `/msg` - Dump the raw conversation history for debugging
* `/undo [n]` - Rewind the graph state by `n` turns
* `/ls` - Force the agent to list the current directory
* `/clr` - Wipe the current session state and start fresh
* `/rld` - Hard reload the Python application
* `exit` - Terminate the session

## 🧠 Skills Registry

The agent features a dynamic "Skills Registry." By placing a `manifest.json` and a `rules.md` file in a subfolder within the `./registry` directory, the agent can dynamically load specific instructional prompts at runtime only when a user's query matches that specific domain. This keeps the base system prompt highly performant and contextually lean.

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the [issues page](https://www.google.com/search?q=https://github.com/yourusername/ai-coding-agent/issues).

## 📄 License

This project is [MIT](https://choosealicense.com/licenses/mit/) licensed.
