"""
Web 搜索技能 - 使用 DuckDuckGo 进行搜索 (via ddgs library)
"""
import json
from ddgs import DDGS


def web_search(query: str, max_results: int = 5) -> str:
    """
    使用 DuckDuckGo 搜索引擎搜索网页。

    Args:
        query: 搜索查询字符串
        max_results: 返回的最大结果数 (默认 5)

    Returns:
        JSON 格式的搜索结果列表
    """
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
            formatted = []
            for r in results:
                formatted.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", "")[:300]
                })

            if not formatted:
                return json.dumps({
                    "message": "未找到搜索结果",
                    "query": query
                }, ensure_ascii=False, indent=2)

            return json.dumps(formatted, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": f"搜索失败: {str(e)}"}, ensure_ascii=False)


if __name__ == "__main__":
    print(web_search("Python MCP protocol tutorial 2024"))
