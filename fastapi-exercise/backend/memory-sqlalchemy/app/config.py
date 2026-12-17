"""读取当前进程配置，进程环境变量优先于本地 .env。"""

import os
from pathlib import Path

from dotenv import load_dotenv

# 1. 加载项目根目录 .env（默认不覆盖进程里已经显式设置的变量）
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

# 2. 数据库连接地址（应用和 Alembic 迁移都依赖它，缺失直接报错）
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL 不存在")

# 3. JWT 签名密钥（由 security.py 在使用认证功能时校验，避免纯迁移命令被它阻塞）
SECRET_KEY = os.getenv("SECRET_KEY")

# 4. SQL 日志开关：默认关闭，排查慢查询或 SQL 细节时再设为 true
DATABASE_ECHO = os.getenv("DATABASE_ECHO", "false").lower() == "true"

# 5. 允许跨域访问的前端源列表（逗号分隔，协议 + 主机 + 端口必须完全匹配）
raw_cors_origins = os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
)
CORS_ORIGINS = [
    origin.strip() for origin in raw_cors_origins.split(",") if origin.strip()
]

# 6. LLM 网关配置（与 SECRET_KEY 同理：仅读取不在此处强校验，避免阻塞纯迁移和旧 CRUD 测试；
#    真正调用模型前再由 app/services/llm.py 检查非空）
BASE_URL = os.getenv("LLM_BASE_URL", "").rstrip("/")
API_KEY = os.getenv("LLM_API_KEY", "")
MODEL = os.getenv("LLM_MODEL", "")
# Embedding 模型名同样延迟校验：真正执行向量入库或检索前再由 app/services/rag.py 检查非空
EMBEDDING_MODEL = os.getenv("LLM_EMBEDDING_MODEL", "")

# Cross-Encoder Rerank 模型名同样延迟校验：仅在触发 hybrid_rerank 时由 app/services/rerank.py 检查
RERANK_MODEL = os.getenv("LLM_RERANK_MODEL", "")
