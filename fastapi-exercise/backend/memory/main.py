"""Memory v1 ASGI 入口。

运行方式：
    SECRET_KEY="dev-local-secret-key-at-least-32-bytes" uv run uvicorn main:app --host 127.0.0.1 --port 8001 --reload
"""

from app import create_app

app = create_app()
