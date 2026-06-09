#!/usr/bin/env python3
"""
MCP Server — Research & Productivity Tools

通过 MCP (Model Context Protocol) 协议暴露工具给 Agent 客户端。
使用 stdio transport，Agent 以子进程方式启动此 Server 并通信。

MCP 工具列表:
  1. web_search     — DuckDuckGo 网页搜索
  2. web_scrape     — 抓取网页纯文本内容
  3. read_file      — 读取本地文件
  4. write_file     — 写入本地文件
  5. list_files     — 列出目录内容
  6. generate_report — 生成 Markdown 研究报告
"""
import json
import os
import re
import sys
from datetime import datetime
from urllib.parse import unquote

import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS
from mcp.server.fastmcp import FastMCP

# Ensure project root in path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Create MCP Server instance
mcp = FastMCP(
    name="Research & Productivity Agent",
    instructions="""This MCP server provides research and productivity tools:
- web_search: Search the web via DuckDuckGo
- web_scrape: Extract text content from URLs
- read_file: Read local files
- write_file: Write content to local files
- list_files: List directory contents
- generate_report: Generate structured Markdown reports""",
)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output")


# ============================================================
# MCP Tool 1: Web Search
# ============================================================
@mcp.tool(
    name="web_search",
    description="搜索互联网，返回相关网页的标题、URL 和摘要。"
                "当你需要查找最新信息、事实或参考资料时使用。",
)
def web_search(query: str, max_results: int = 5) -> str:
    """Search the web using DuckDuckGo and return formatted results."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
            formatted = []
            for r in results:
                formatted.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", "")[:300],
                })
            if not formatted:
                return json.dumps({"message": "未找到搜索结果", "query": query}, ensure_ascii=False, indent=2)
            return json.dumps(formatted, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": f"搜索失败: {str(e)}"}, ensure_ascii=False)


# ============================================================
# MCP Tool 2: Web Scrape
# ============================================================
@mcp.tool(
    name="web_scrape",
    description="抓取指定 URL 的网页内容，提取纯文本。"
                "当你需要深入阅读某个网页的具体内容时使用。",
)
def web_scrape(url: str, max_length: int = 5000) -> str:
    """Fetch and extract text content from a URL."""
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        with httpx.Client(timeout=15, follow_redirects=True) as client:
            response = client.get(url, headers=headers)
            response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        title = soup.title.string if soup.title else "No Title"
        text = soup.get_text(separator="\n", strip=True)
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        text = "\n".join(lines)

        if len(text) > max_length:
            text = text[:max_length] + f"\n\n... (内容被截断，原长度 {len(text)} 字符)"

        return json.dumps({
            "url": url, "title": title, "content": text, "length": len(text),
        }, ensure_ascii=False, indent=2)

    except httpx.HTTPStatusError as e:
        return json.dumps({"error": f"HTTP {e.response.status_code}"}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"抓取失败: {str(e)}"}, ensure_ascii=False)


# ============================================================
# MCP Tool 3: Read File
# ============================================================
@mcp.tool(
    name="read_file",
    description="读取本地文件内容。支持文本文件 (.txt, .md, .py, .json 等)。",
)
def read_file(file_path: str, max_lines: int = 200) -> str:
    """Read contents of a local file."""
    try:
        if not os.path.exists(file_path):
            return json.dumps({"error": f"文件不存在: {file_path}"}, ensure_ascii=False)

        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        total_lines = len(lines)
        content = "".join(lines[:max_lines])

        result = {
            "file_path": os.path.abspath(file_path),
            "total_lines": total_lines,
            "displayed_lines": min(total_lines, max_lines),
            "size_bytes": os.path.getsize(file_path),
            "content": content,
        }
        if total_lines > max_lines:
            result["warning"] = f"文件共 {total_lines} 行，仅显示前 {max_lines} 行"

        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": f"读取失败: {str(e)}"}, ensure_ascii=False)


# ============================================================
# MCP Tool 4: Write File
# ============================================================
@mcp.tool(
    name="write_file",
    description="将内容写入本地文件。可用于保存研究结果、生成报告等。",
)
def write_file(file_path: str, content: str, append: bool = False) -> str:
    """Write content to a local file."""
    try:
        os.makedirs(os.path.dirname(file_path) or ".", exist_ok=True)
        mode = "a" if append else "w"
        with open(file_path, mode, encoding="utf-8") as f:
            f.write(content)

        return json.dumps({
            "success": True,
            "file_path": os.path.abspath(file_path),
            "mode": "append" if append else "overwrite",
            "bytes_written": len(content.encode("utf-8")),
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": f"写入失败: {str(e)}"}, ensure_ascii=False)


# ============================================================
# MCP Tool 5: List Files
# ============================================================
@mcp.tool(
    name="list_files",
    description="列出指定目录中的所有文件和子目录。",
)
def list_files(directory: str = ".") -> str:
    """List files and directories in a given path."""
    try:
        items = []
        for entry in os.listdir(directory):
            full_path = os.path.join(directory, entry)
            stat = os.stat(full_path)
            items.append({
                "name": entry,
                "type": "directory" if os.path.isdir(full_path) else "file",
                "size_bytes": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            })
        items.sort(key=lambda x: (x["type"], x["name"]))

        return json.dumps({
            "directory": os.path.abspath(directory),
            "count": len(items),
            "items": items,
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": f"列出失败: {str(e)}"}, ensure_ascii=False)


# ============================================================
# MCP Tool 6: Generate Report
# ============================================================
@mcp.tool(
    name="generate_report",
    description="根据研究内容生成结构化的 Markdown 报告并保存到 output 目录。"
                "当你完成研究后，使用此工具来整理和保存最终成果。",
)
def generate_report(topic: str, content: str, filename: str = "") -> str:
    """Generate and save a Markdown report."""
    try:
        if not filename:
            safe_topic = "".join(c if c.isalnum() or c in " _-" else "_" for c in topic)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{safe_topic}_{timestamp}.md"

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filepath = os.path.join(OUTPUT_DIR, filename)

        report = f"""# {topic}

> 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
> 本报告由 AI Research Agent 通过 MCP 协议生成

---

{content}

---

*Report generated by Research & Productivity Agent — BYOA Lab (MCP)*
"""
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)

        return json.dumps({
            "success": True,
            "file_path": os.path.abspath(filepath),
            "filename": filename,
            "topic": topic,
            "content_length": len(content),
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": f"报告生成失败: {str(e)}"}, ensure_ascii=False)


# ============================================================
# Entry Point
# ============================================================
if __name__ == "__main__":
    # Run MCP server over stdio transport
    mcp.run(transport="stdio")
