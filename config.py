import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# LLM Backend 配置
# ============================================================
# LLM_BACKEND: "openai" | "ollama"
#   - openai : 使用 OpenAI API，需要 API Key
#   - ollama : 使用本地 Ollama，免费，无需 API Key
LLM_BACKEND = os.getenv("LLM_BACKEND", "ollama").lower()

# OpenAI 配置
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

# Ollama 配置 (本地运行)
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")  # 推荐: qwen3:4b, qwen2.5:7b, llama3.2

# 根据后端自动选择模型和 API 配置
if LLM_BACKEND == "ollama":
    MODEL_NAME = OLLAMA_MODEL
    API_KEY = "ollama"  # Ollama 不需要真实 key，dummy 即可
    BASE_URL = OLLAMA_BASE_URL
else:
    MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o-mini")
    API_KEY = OPENAI_API_KEY
    BASE_URL = OPENAI_BASE_URL

MAX_TOOL_ITERATIONS = int(os.getenv("MAX_TOOL_ITERATIONS", "10"))
OUTPUT_DIR = os.getenv("OUTPUT_DIR", "./output")
