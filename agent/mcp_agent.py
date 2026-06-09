"""
MCP Agent Client — 通过 MCP 协议连接工具服务器的智能代理

MCP (Model Context Protocol) 架构:
  ┌──────────────┐     stdio (MCP)      ┌──────────────┐
  │  Agent       │ ◄──────────────────► │  MCP Server  │
  │  (Client)    │   list_tools /       │  (Tools)     │
  │              │   call_tool          │              │
  └──────┬───────┘                      └──────────────┘
         │ 兼容 API (支持两种后端)
         ▼
  ┌──────────────────────────────┐
  │  LLM 后端 (二选一):          │
  │  • OpenAI API (需 API Key)   │
  │  • Ollama 本地 (免费,无需Key) │
  └──────────────────────────────┘

流程:
  1. Agent 启动 MCP Server 子进程
  2. 通过 MCP list_tools 发现可用工具
  3. 将 MCP 工具转换为 OpenAI function calling 格式
  4. 用户任务 → LLM 决策 → MCP call_tool → 结果返回 LLM → 循环
"""
import asyncio
import json
import logging
import sys
from contextlib import AsyncExitStack
from typing import Any

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from openai import AsyncOpenAI

import config
from agent.prompts import SYSTEM_PROMPT

logging.basicConfig(level=logging.WARNING, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("mcp_agent")


class MCPAgent:
    """
    MCP Agent — 通过 MCP 协议与工具服务器通信的智能代理。

    与之前 function-calling-only 版本的关键区别：
    - 工具定义不再硬编码在 agent 中，而是从 MCP Server 动态发现
    - 工具调用通过 MCP call_tool 协议，而非本地函数调用
    - Server 和 Agent 进程分离，完全解耦
    """

    def __init__(self):
        self.openai_client = AsyncOpenAI(
            api_key=config.API_KEY,
            base_url=config.BASE_URL,
        )
        self.model = config.MODEL_NAME
        self.backend = config.LLM_BACKEND
        self.max_iterations = config.MAX_TOOL_ITERATIONS
        self.tool_call_history: list[dict] = []
        self.mcp_tools: list[dict] = []  # MCP tools converted to OpenAI format

    async def connect(self) -> list[dict]:
        """
        启动 MCP Server 子进程，建立 MCP 连接，并发现可用工具。

        Returns:
            OpenAI function calling 格式的工具列表
        """
        self.exit_stack = AsyncExitStack()

        # Step 1: 配置 MCP Server 启动参数 (stdio 子进程)
        server_params = StdioServerParameters(
            command=sys.executable,  # python
            args=["mcp_server.py"],  # 启动 MCP Server
        )

        # Step 2: 建立 stdio 传输
        stdio_transport = await self.exit_stack.enter_async_context(
            stdio_client(server_params)
        )
        read_stream, write_stream = stdio_transport

        # Step 3: 创建 MCP 客户端会话
        self.session = await self.exit_stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )

        # Step 4: 初始化 MCP 连接 (握手)
        await self.session.initialize()
        logger.info("MCP 连接已建立")

        # Step 5: 从 MCP Server 发现可用工具列表
        mcp_tools_result = await self.session.list_tools()
        raw_tools = mcp_tools_result.tools

        logger.info(f"发现 {len(raw_tools)} 个 MCP 工具: {[t.name for t in raw_tools]}")

        # Step 6: 将 MCP 工具转换为 OpenAI function calling 格式
        self.mcp_tools = self._convert_mcp_tools_to_openai(raw_tools)

        return self.mcp_tools

    def _convert_mcp_tools_to_openai(self, mcp_tools: list) -> list[dict]:
        """
        将 MCP Tool 对象转换为 OpenAI function calling 格式。

        MCP Tool 结构 (mcp.types.Tool):
          - name: str
          - description: str | None
          - inputSchema: dict (JSON Schema)

        转换目标 (OpenAI format):
          {
            "type": "function",
            "function": {
              "name": "...",
              "description": "...",
              "parameters": {...}  # JSON Schema
            }
          }
        """
        openai_tools = []
        for t in mcp_tools:
            schema = t.inputSchema if hasattr(t, 'inputSchema') and t.inputSchema else {
                "type": "object",
                "properties": {},
            }
            openai_tools.append({
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description or "",
                    "parameters": schema,
                },
            })
        return openai_tools

    async def run(self, user_task: str) -> str:
        """
        运行 MCP Agent 完成用户任务。

        核心循环 (MCP 版本):
          用户任务 → LLM 思考 → 通过 MCP 调用工具 → 结果返回 LLM → 继续/完成
        """
        await self.connect()

        logger.info(f"Agent 启动 (MCP), 任务: {user_task[:100]}...")
        self.tool_call_history = []

        # 构建初始消息
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_task},
        ]

        for iteration in range(self.max_iterations):
            logger.info(f"--- 迭代 {iteration + 1}/{self.max_iterations} ---")

            # Step 1: 调用 LLM
            response = await self.openai_client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self.mcp_tools,
                tool_choice="auto",
            )

            choice = response.choices[0]
            message = choice.message

            # 将 LLM 响应加入历史
            messages.append(message.model_dump())

            # Step 2: 检查是否需要调用工具
            if message.tool_calls:
                # 批量处理所有 tool calls
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    tool_args = json.loads(tool_call.function.arguments)

                    logger.info(f"MCP call_tool: {tool_name}({json.dumps(tool_args, ensure_ascii=False)})")

                    # Step 3: 通过 MCP 协议调用工具
                    try:
                        mcp_result = await self.session.call_tool(tool_name, tool_args)
                        # MCP 返回的结果在 .content 中
                        tool_result = self._extract_tool_result(mcp_result)
                    except Exception as e:
                        tool_result = json.dumps({"error": f"MCP 调用失败: {str(e)}"}, ensure_ascii=False)

                    # 记录调用历史
                    self.tool_call_history.append({
                        "tool": tool_name,
                        "args": tool_args,
                        "result_preview": tool_result[:200] + "..."
                        if len(tool_result) > 200
                        else tool_result,
                    })

                    # Step 4: 将工具结果返回给 LLM
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": tool_result,
                    })

                    logger.info(f"工具结果: {len(tool_result)} 字符")

            else:
                # LLM 完成，返回最终回复
                final = message.content or ""
                logger.info(f"Agent 完成 (MCP), 共 {len(self.tool_call_history)} 次工具调用")
                return final

        # 达到最大迭代次数
        logger.warning(f"达到最大迭代 {self.max_iterations} 次")
        messages.append({
            "role": "user",
            "content": "已达到最大工具调用次数。请基于已有信息给出最终回答。",
        })
        final = await self.openai_client.chat.completions.create(
            model=self.model,
            messages=messages,
        )
        return final.choices[0].message.content or ""

    def _extract_tool_result(self, mcp_result: Any) -> str:
        """
        从 MCP call_tool 返回结果中提取文本内容。

        MCP 返回的 CallToolResult 包含 .content 列表，
        每个 item 可能是 TextContent (有 .text) 或其它类型。
        """
        if hasattr(mcp_result, "content") and mcp_result.content:
            texts = []
            for item in mcp_result.content:
                if hasattr(item, "text"):
                    texts.append(item.text)
                elif isinstance(item, dict) and "text" in item:
                    texts.append(item["text"])
                elif hasattr(item, "data"):
                    texts.append(str(item.data))
                else:
                    texts.append(str(item))
            return "\n".join(texts)
        return str(mcp_result)

    def get_tool_history_summary(self) -> str:
        """工具调用历史摘要"""
        if not self.tool_call_history:
            return "未调用任何工具"
        lines = []
        for i, call in enumerate(self.tool_call_history, 1):
            args_str = json.dumps(call["args"], ensure_ascii=False)
            lines.append(f"{i}. **{call['tool']}**({args_str})")
        return "\n".join(lines)

    async def cleanup(self):
        """清理资源，关闭 MCP 连接和子进程"""
        if hasattr(self, "exit_stack"):
            await self.exit_stack.aclose()
            logger.info("MCP 连接已关闭")
