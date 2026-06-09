# Research & Productivity Agent — MCP Architecture

## BYOA Lab - Experiment 2

### MCP 架构

```
┌──────────────────┐         MCP (stdio)        ┌─────────────────────┐
│   main.py        │ ◄────────────────────────► │   mcp_server.py     │
│   (Agent Client) │   list_tools / call_tool   │   (Tool Server)     │
│                  │                            │                     │
│   兼容 API ──────►│   LLM Backend              │   web_search        │
│                  │   • OpenAI API (云,需Key)   │   web_scrape        │
│                  │   • Ollama (本地,免费)      │   read_file         │
│                  │                            │   write_file        │
│                  │                            │   list_files        │
│                  │                            │   generate_report   │
└──────────────────┘                            └─────────────────────┘
```

### 项目结构

```
lab2byoa/
├── mcp_server.py           # MCP Tool Server (所有工具在此定义)
├── main.py                 # CLI 入口 (Agent 客户端)
├── agent/
│   ├── mcp_agent.py        # MCP Agent 编排循环 (支持双后端)
│   ├── prompts.py          # System Prompt
│   ├── tools.py            # [legacy] 旧版工具定义 (保留作参考)
│   └── core.py             # [legacy] 旧版 function-calling-only agent
├── skills/                 # 技能底层实现 (web, file, report)
│   ├── web_search.py
│   ├── web_scraper.py
│   ├── file_ops.py
│   └── report_gen.py
├── config.py               # 配置管理 (支持 OpenAI / Ollama)
├── requirements.txt
└── .env                    # 配置文件
```

### 安装与运行

#### 方式一：Ollama 本地后端（推荐，免费无需 API Key）

```bash
# 1. 安装 Ollama
#    下载安装: https://ollama.com/download
#    或使用 brew: brew install ollama

# 2. 拉取模型（推荐 qwen2.5:7b，中文能力强、支持工具调用）
ollama pull qwen2.5:7b

# 3. 安装 Python 依赖
pip install -r requirements.txt

# 4. 运行 Agent (默认使用 Ollama)
python main.py

# 5. 输入 /demo 运行演示任务
```

#### 方式二：OpenAI API

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 .env
echo 'LLM_BACKEND=openai' > .env
echo 'OPENAI_API_KEY=sk-your-key-here' >> .env

# 3. 运行 Agent
python main.py
```

### 配置文件 (.env)

```bash
# --- 后端选择 ---
LLM_BACKEND=ollama              # ollama | openai

# --- Ollama 配置 ---
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=qwen2.5:7b         # 可选: llama3.2, mistral, qwen2.5:14b 等

# --- OpenAI 配置 ---
# OPENAI_API_KEY=sk-your-key
# OPENAI_BASE_URL=https://api.openai.com/v1
# MODEL_NAME=gpt-4o-mini
```

### MCP 工具列表

| 工具 | 描述 |
|------|------|
| `web_search` | DuckDuckGo 网页搜索 |
| `web_scrape` | 抓取网页纯文本内容 |
| `read_file` | 读取本地文件 |
| `write_file` | 写入本地文件 |
| `list_files` | 列出目录内容 |
| `generate_report` | 生成 Markdown 研究报告 |

### 技术栈

- **MCP (Model Context Protocol)**: 工具服务器与 Agent 之间的标准通信协议
- **OpenAI Function Calling**: LLM 决策层的工具调用格式（兼容 OpenAI / Ollama）
- **FastMCP**: Python MCP SDK，简化 Server 开发
- **Ollama**: 本地 LLM 运行时，免费、无需 API Key
- **async/await**: 全异步架构
- **stdio transport**: 进程间通信方式
