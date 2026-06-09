#!/usr/bin/env python3
"""
Research & Productivity Agent — CLI 入口

BYOA (Bring Your Own Agent) 实验 — 基于 MCP 协议架构

架构:
  ┌──────────┐      MCP over stdio      ┌──────────────┐
  │  main.py │ ◄──────────────────────► │  mcp_server  │
  │ (Agent)  │   list_tools/call_tool   │  (Tools)     │
  └────┬─────┘                          └──────────────┘
       │ 兼容 API
       ▼
  ┌────────────────────────────────┐
  │  LLM 后端 (二选一):             │
  │  • OpenAI API (云, 需 Key)      │
  │  • Ollama (本地, 免费, 无需Key) │
  └────────────────────────────────┘
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

import config
from agent import MCPAgent

console = Console()


def print_banner():
    banner = """
╔══════════════════════════════════════════════════╗
║     🔬 Research & Productivity Agent            ║
║     BYOA Lab - Experiment 2                     ║
║     Architecture: MCP (Model Context Protocol)   ║
╚══════════════════════════════════════════════════╝
    """
    console.print(banner, style="bold cyan")


def print_help():
    table = Table(title="可用命令")
    table.add_column("命令", style="cyan")
    table.add_column("说明", style="green")
    table.add_row("/help", "显示此帮助信息")
    table.add_row("/demo", "运行演示任务")
    table.add_row("/quit", "退出程序")
    table.add_row("<任意文本>", "输入研究任务，Agent 将通过 MCP 协议调用工具完成")
    console.print(table)


async def run_demo():
    """运行演示任务 — 展示完整的 MCP 工作流"""
    console.print(Panel(
        "演示任务: 研究 MCP (Model Context Protocol) 并生成报告\n"
        "流程: Agent → MCP → web_search → MCP → web_scrape → MCP → generate_report",
        style="bold yellow"
    ))

    task = (
        "请帮我研究 Model Context Protocol (MCP) 是什么，它的核心概念是什么，"
        "以及它为什么重要。搜索相关信息，抓取最权威的页面，"
        "最后生成一份结构化的 Markdown 研究报告。"
    )
    console.print(f"\n[bold]任务:[/bold] {task}\n")

    agent = MCPAgent()
    try:
        with console.status("[bold green]Agent 通过 MCP 协议连接工具服务器...", spinner="dots"):
            response = await agent.run(task)

        console.print("\n" + "=" * 60)
        console.print("[bold green]Agent 回复 (MCP):[/bold green]\n")
        console.print(Markdown(response))

        history = agent.get_tool_history_summary()
        console.print(Panel(history, title="MCP 工具调用历史", border_style="blue"))
    finally:
        await agent.cleanup()


async def handle_task(user_input: str):
    """处理用户任务"""
    agent = MCPAgent()
    try:
        with console.status("[bold green]Agent 通过 MCP 协议工作中...", spinner="dots"):
            response = await agent.run(user_input)

        console.print("\n" + "=" * 60)
        console.print("[bold green]Agent:[/bold green]\n")
        console.print(Markdown(response))

        history = agent.get_tool_history_summary()
        if history != "未调用任何工具":
            console.print(Panel(history, title="MCP 工具调用", border_style="blue"))
    finally:
        await agent.cleanup()


async def main():
    print_banner()

    # 检查后端配置
    if config.LLM_BACKEND == "openai" and not config.OPENAI_API_KEY:
        console.print("[bold red]错误: 使用 OpenAI 后端但未设置 OPENAI_API_KEY[/bold red]")
        console.print("请在 .env 文件中设置: OPENAI_API_KEY=your-key-here")
        console.print("或切换到 Ollama 本地后端: LLM_BACKEND=ollama")
        sys.exit(1)

    if config.LLM_BACKEND == "ollama":
        console.print(f"[dim]后端: Ollama (本地) | 模型: {config.MODEL_NAME}[/dim]")
    else:
        console.print(f"[dim]后端: OpenAI | 模型: {config.MODEL_NAME}[/dim]")
    console.print(f"[dim]协议: MCP (Model Context Protocol) over stdio[/dim]\n")

    print_help()

    while True:
        try:
            user_input = console.input("\n[bold cyan]你:[/bold cyan] ").strip()

            if not user_input:
                continue

            if user_input.lower() in ("/quit", "/exit", "quit", "exit"):
                console.print("[yellow]再见！[/yellow]")
                break

            if user_input.lower() == "/help":
                print_help()
                continue

            if user_input.lower() == "/demo":
                await run_demo()
                continue

            await handle_task(user_input)

        except KeyboardInterrupt:
            console.print("\n[yellow]再见！[/yellow]")
            break
        except Exception as e:
            console.print(f"[bold red]错误: {e}[/bold red]")


if __name__ == "__main__":
    asyncio.run(main())
