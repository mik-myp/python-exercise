"""Memory v1 ASGI 入口。

运行方式：
    SECRET_KEY="dev-secret-key" uv run uvicorn main:app --host 127.0.0.1 --port 8001 --reload
"""

from app import create_app

app = create_app()
