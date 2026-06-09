"""
文件操作技能 - 读写本地文件
"""
import json
import os
from datetime import datetime


def read_file(file_path: str, max_lines: int = 200) -> str:
    """
    读取本地文件内容。

    Args:
        file_path: 文件路径
        max_lines: 最大读取行数 (默认 200)

    Returns:
        JSON 格式的文件内容
    """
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
            "content": content
        }

        if total_lines > max_lines:
            result["warning"] = f"文件共 {total_lines} 行，仅显示前 {max_lines} 行"

        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        return json.dumps({"error": f"读取失败: {str(e)}"}, ensure_ascii=False)


def write_file(file_path: str, content: str, append: bool = False) -> str:
    """
    写入内容到本地文件。

    Args:
        file_path: 文件路径
        content: 要写入的内容
        append: 是否追加模式 (默认覆盖)

    Returns:
        JSON 格式的操作结果
    """
    try:
        os.makedirs(os.path.dirname(file_path) or ".", exist_ok=True)

        mode = "a" if append else "w"
        with open(file_path, mode, encoding="utf-8") as f:
            f.write(content)

        return json.dumps({
            "success": True,
            "file_path": os.path.abspath(file_path),
            "mode": "append" if append else "overwrite",
            "bytes_written": len(content.encode("utf-8"))
        }, ensure_ascii=False, indent=2)

    except Exception as e:
        return json.dumps({"error": f"写入失败: {str(e)}"}, ensure_ascii=False)


def list_files(directory: str = ".") -> str:
    """
    列出目录中的文件。

    Args:
        directory: 目录路径 (默认当前目录)

    Returns:
        JSON 格式的文件列表
    """
    try:
        items = []
        for entry in os.listdir(directory):
            full_path = os.path.join(directory, entry)
            stat = os.stat(full_path)
            items.append({
                "name": entry,
                "type": "directory" if os.path.isdir(full_path) else "file",
                "size_bytes": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
            })

        items.sort(key=lambda x: (x["type"], x["name"]))

        return json.dumps({
            "directory": os.path.abspath(directory),
            "count": len(items),
            "items": items
        }, ensure_ascii=False, indent=2)

    except Exception as e:
        return json.dumps({"error": f"列出失败: {str(e)}"}, ensure_ascii=False)


if __name__ == "__main__":
    print(list_files("."))
