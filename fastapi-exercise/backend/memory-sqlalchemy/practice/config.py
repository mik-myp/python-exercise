"""读取 practice 练习脚本共用的 LLM 环境变量配置。"""

import os
from pathlib import Path

from dotenv import load_dotenv

# 加载项目根目录 .env
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

BASE_URL = os.getenv("LLM_BASE_URL", "").rstrip("/")
API_KEY = os.getenv("LLM_API_KEY", "")
MODEL = os.getenv("LLM_MODEL", "")
EMBEDDING_MODEL = os.getenv("LLM_EMBEDDING_MODEL", "")

if not BASE_URL or not API_KEY or not MODEL or not EMBEDDING_MODEL:
    raise RuntimeError(
        "请先在 .env 中配置 LLM_BASE_URL、LLM_API_KEY、LLM_MODEL 和 LLM_EMBEDDING_MODEL"
    )
