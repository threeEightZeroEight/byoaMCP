<p align="center">
  <h1 align="center">🔬 Research & Productivity Agent</h1>
  <p align="center">
    <em>An AI research assistant built on <strong>MCP (Model Context Protocol)</strong> —<br/>
    search the web, scrape content, manage files, and generate reports —<br/>
    powered by local LLMs (Ollama) or OpenAI, zero API key required.</em>
  </p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10+-blue?logo=python" alt="Python">
  <img src="https://img.shields.io/badge/MCP-1.x-purple?logo=anthropic" alt="MCP">
  <img src="https://img.shields.io/badge/LLM-Ollama_%7C_OpenAI-green" alt="LLM">
  <img src="https://img.shields.io/badge/license-MIT-brightgreen" alt="License">
</p>

---

## ✨ Highlights

- **Zero-cost local execution** — runs on [Ollama](https://ollama.com) with offline models, no API key needed
- **MCP-native** — tools are exposed via the Model Context Protocol, cleanly decoupled from the agent
- **Dual LLM backend** — switch between local Ollama and cloud OpenAI with one config line
- **6 built-in tools** — web search, web scraping, file I/O (read/write/list), and report generation
- **Fully async** — built on Python `asyncio` with streaming MCP communication over stdio

---

## 🏗️ Architecture

```
┌──────────────────┐       MCP (stdio)        ┌─────────────────────┐
│   main.py         │ ◄─────────────────────► │   mcp_server.py      │
│   (Agent Client)  │  list_tools / call_tool │   (Tool Server)      │
│                   │                         │                      │
│   OpenAI-compat ──►  LLM Backend            │   • web_search       │
│       API         │  • Ollama (local, free) │   • web_scrape       │
│                   │  • OpenAI API (cloud)   │   • read_file        │
│                   │                         │   • write_file       │
│                   │                         │   • list_files       │
│                   │                         │   • generate_report  │
└──────────────────┘                         └─────────────────────┘
```

The agent spawns the MCP server as a child process. At startup, it calls `ListTools` to dynamically discover available tools. Then the orchestration loop kicks in:

```
User Task → LLM decides which tool to call → Agent invokes via MCP CallTool
→ Server executes → Result returned to LLM → Repeat until done
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Ollama** (for zero-cost local mode) — [Download](https://ollama.com/download)

### 1. Install Ollama & pull a model

```bash
# Install Ollama (macOS)
brew install ollama

# Pull a model with tool-calling support
ollama pull qwen3:4b       # ~2.5 GB — recommended for Chinese + English
# ollama pull llama3.2      # alternative
# ollama pull qwen2.5:7b    # better quality, ~4.7 GB
```

### 2. Clone & install dependencies

```bash
git clone <your-repo-url>
cd lab2byoa

pip install -r requirements.txt
```

### 3. Configure (optional — defaults work out of the box)

```bash
cp .env.example .env
```

Default configuration uses Ollama with `qwen3:4b`. No changes needed.

### 4. Run

```bash
python main.py
```

Type `/demo` to see the agent in action, or ask any research question:

```
你: 研究一下量子计算的最新进展，并生成一份报告
你: /demo    # 运行内置演示任务
你: /help    # 显示命令帮助
你: /quit    # 退出
```

---

## 🔧 Configuration

All settings go in `.env`:

```bash
# Backend: "ollama" (default, free) or "openai"
LLM_BACKEND=ollama

# Ollama settings
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=qwen3:4b

# OpenAI settings (only needed when LLM_BACKEND=openai)
# OPENAI_API_KEY=sk-your-key
# OPENAI_BASE_URL=https://api.openai.com/v1
# MODEL_NAME=gpt-4o-mini

# Max tool-call iterations per task
MAX_TOOL_ITERATIONS=10

# Report output directory
OUTPUT_DIR=./output
```

| Setting | Default | Description |
|---------|---------|-------------|
| `LLM_BACKEND` | `ollama` | LLM provider: `ollama` or `openai` |
| `OLLAMA_MODEL` | `qwen3:4b` | Any Ollama model with function-calling support |
| `MAX_TOOL_ITERATIONS` | `10` | Max tool-calling rounds per task |

---

## 🛠️ Tools

| # | Tool | Description |
|---|------|-------------|
| 1 | `web_search` | Search the web via DuckDuckGo — returns title, URL, snippet |
| 2 | `web_scrape` | Extract clean text from any URL (httpx + BeautifulSoup) |
| 3 | `read_file` | Read local text files (.txt, .md, .py, .json, etc.) |
| 4 | `write_file` | Write content to disk (overwrite or append mode) |
| 5 | `list_files` | List directory contents with size and modification time |
| 6 | `generate_report` | Generate a structured Markdown report and save to `output/` |

All tools are registered on the MCP server (`mcp_server.py`) and discovered dynamically by the agent at startup.

---

## 📂 Project Structure

```
lab2byoa/
├── main.py                  # CLI entry point
├── mcp_server.py            # MCP tool server (6 tools, stdio transport)
├── config.py                # Dual-backend config (Ollama / OpenAI)
├── requirements.txt         # Python dependencies
├── .env.example             # Config template
│
├── agent/                   # Agent core
│   ├── __init__.py          # Public API: MCPAgent
│   ├── mcp_agent.py         # Orchestration loop + MCP client
│   └── prompts.py           # System prompt (agent's "brain")
│
└── skills/                  # Tool implementations
    ├── __init__.py
    ├── web_search.py        # DuckDuckGo search (ddgs)
    ├── web_scraper.py       # URL content extraction
    ├── file_ops.py          # File read/write/list
    └── report_gen.py        # Markdown report generation
```

---

## 🧠 How It Works

### MCP Protocol Flow

```
1. Agent starts          → spawns mcp_server.py as subprocess (stdio)
2. MCP handshake         → InitializeRequest / InitializeResult
3. Tool discovery        → ListToolsRequest → 6 tool schemas returned
4. Schema conversion     → MCP JSON Schema → OpenAI function calling format
5. Orchestration loop    → User query → LLM → MCP CallTool → result → LLM → ...
6. Cleanup               → Agent shuts down server process
```

### Agent Loop (simplified)

```python
async def run(self, task):
    await self.connect()          # MCP handshake + tool discovery
    messages = [system_prompt, task]

    for _ in range(max_iterations):
        response = await llm.chat(messages, tools=mcp_tools)

        if response.has_tool_calls():
            for call in response.tool_calls:
                result = await session.call_tool(call.name, call.args)
                messages.append(tool_result)
        else:
            return response.content   # Done!
```

---

## 🔄 Switching LLM Backends

**Ollama → OpenAI：**

```bash
# .env
LLM_BACKEND=openai
OPENAI_API_KEY=sk-your-key-here
MODEL_NAME=gpt-4o-mini
```

That's it — no code changes required. The agent uses an OpenAI-compatible API for both backends.

---

## 📋 Tech Stack

| Component | Technology |
|-----------|-----------|
| Protocol | [MCP (Model Context Protocol)](https://modelcontextprotocol.io) |
| MCP SDK | `mcp` Python SDK (`FastMCP`, `ClientSession`) |
| Transport | stdio (subprocess) |
| LLM API | OpenAI-compatible (`AsyncOpenAI`) |
| Local LLM | [Ollama](https://ollama.com) |
| Web Search | DuckDuckGo (`ddgs`) |
| HTTP | `httpx` |
| HTML Parse | `beautifulsoup4` |
| UI | `rich` (formatted terminal output) |
| Async | `asyncio` |

---

## 📄 License

MIT
