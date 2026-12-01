import os
from pathlib import Path
from uuid import uuid4

from app.deps import get_db
from app.main import app
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def test_login_uses_test_database():
    """确认登录请求注入的 Session 来自测试库。"""
    # 1. 读取并校验测试连接，创建本次测试使用的 Engine
    raw_url = os.getenv("TEST_DATABASE_URL")
    if not raw_url:
        raise RuntimeError("TEST_DATABASE_URL 不存在")

    test_url = make_url(raw_url)
    if (
        test_url.get_backend_name() != "postgresql"
        or test_url.database != "memory_v2_test"
    ):
        raise RuntimeError("本测试只允许连接 PostgreSQL 的 memory_v2_test")

    test_engine = create_engine(test_url)
    used_databases = []

    # 2. 定义替代依赖，为请求提供只读的测试 Session
    def override_get_db():
        """提供测试 Session，并记录实际连接到的库名。"""
        with Session(test_engine, autoflush=False) as db:
            # 1. 把本次事务设为只读，再记录实际库名
            db.execute(text("SET TRANSACTION READ ONLY"))
            used_databases.append(db.scalar(text("SELECT current_database()")))

            # 2. 把同一个 Session 交给登录接口使用
            yield db

    # 3. 安装替代依赖，发请求并检查响应和实际库名
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v2/auth/login",
                json={
                    "username": f"missing_{uuid4().hex}",
                    "password": "test-password",
                },
            )

        assert response.status_code == 401
        assert response.json() == {"detail": "用户名或密码错误"}
        assert used_databases == ["memory_v2_test"]
    finally:
        # 4. 移除本次替换，释放测试 Engine 的连接池
        app.dependency_overrides.pop(get_db, None)
        test_engine.dispose()
