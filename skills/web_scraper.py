"""
Web 抓取技能 - 获取并解析网页内容
"""
import json
import httpx
from bs4 import BeautifulSoup


def web_scrape(url: str, max_length: int = 5000) -> str:
    """
    抓取指定 URL 的网页内容并提取纯文本。

    Args:
        url: 要抓取的网页 URL
        max_length: 返回内容的最大字符数 (默认 5000)

    Returns:
        JSON 格式的抓取结果，包含标题和文本内容
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }
        with httpx.Client(timeout=15, follow_redirects=True) as client:
            response = client.get(url, headers=headers)
            response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # 移除脚本和样式标签
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        title = soup.title.string if soup.title else "No Title"
        text = soup.get_text(separator="\n", strip=True)

        # 压缩空白行
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        text = "\n".join(lines)

        if len(text) > max_length:
            text = text[:max_length] + f"\n\n... (内容被截断，原长度 {len(text)} 字符)"

        return json.dumps({
            "url": url,
            "title": title,
            "content": text,
            "length": len(text)
        }, ensure_ascii=False, indent=2)

    except httpx.HTTPStatusError as e:
        return json.dumps({"error": f"HTTP 错误: {e.response.status_code}"}, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"抓取失败: {str(e)}"}, ensure_ascii=False)


if __name__ == "__main__":
    result = web_scrape("https://en.wikipedia.org/wiki/Model_Context_Protocol")
    print(result[:1000])
