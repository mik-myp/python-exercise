"""测试套件共用夹具：隔离测试库、外层事务 + SAVEPOINT 回滚与账号/资源快捷工厂。"""

import os
from pathlib import Path
from uuid import uuid4

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

# 1. 在首次导入 app.* 之前读取并校验 TEST_DATABASE_URL，防止应用 Engine 连上开发库
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

RAW_TEST_URL = os.getenv("TEST_DATABASE_URL")
if not RAW_TEST_URL:
    raise RuntimeError("TEST_DATABASE_URL 不存在")

TEST_URL = make_url(RAW_TEST_URL)
if TEST_URL.get_backend_name() != "postgresql" or TEST_URL.database != "memory_v2_test":
    raise RuntimeError("测试只允许连接 PostgreSQL 的 memory_v2_test")

# 2. 切换当前进程环境变量后再导入应用模块，让全局配置全部指向隔离测试环境
os.environ["DATABASE_URL"] = RAW_TEST_URL
os.environ["DATABASE_ECHO"] = "false"
os.environ["SECRET_KEY"] = "memory-v2-test-secret-key-at-least-32-bytes"
os.environ["CORS_ORIGINS"] = "http://localhost:5173,http://127.0.0.1:5173"

from fastapi.testclient import TestClient  # noqa: E402

from app.deps import get_db  # noqa: E402
from app.main import app  # noqa: E402

TEST_PASSWORD = "test-only-password"


@pytest.fixture(scope="session")
def test_engine():
    """会话级测试 Engine：启动前核对库名与 Alembic 迁移头，结束时释放连接池。"""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    engine = create_engine(TEST_URL, pool_pre_ping=True)

    # 1. 在只读事务中核对真实库名与最新迁移版本号
    with engine.connect() as connection:
        connection.execute(text("SET TRANSACTION READ ONLY"))
        assert connection.scalar(text("SELECT current_database()")) == "memory_v2_test"

        expected_head = ScriptDirectory.from_config(
            Config(str(ROOT / "alembic.ini"))
        ).get_current_head()
        actual_head = connection.scalar(
            text("SELECT version_num FROM alembic_version")
        )
        assert actual_head == expected_head

    # 2. 整个测试会话复用同一连接池，结束时统一销毁
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db_connection(test_engine):
    """为单条测试开启独立连接与外层事务，测试结束时统一回滚撤销全部写入。"""
    with test_engine.connect() as connection:
        outer_tx = connection.begin()
        try:
            yield connection
        finally:
            outer_tx.rollback()


@pytest.fixture
def client(db_connection):
    """为单条测试提供替换了 get_db 的 TestClient，路由 commit 落在 SAVEPOINT 上。"""

    def override_get_db():
        """为每次 HTTP 请求创建绑定外层连接的 SAVEPOINT 会话。"""
        with Session(
            bind=db_connection,
            autoflush=False,
            join_transaction_mode="create_savepoint",
        ) as db:
            yield db

    # 1. 安装依赖替换，使本条用例中的所有请求都共用同一个外层事务
    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        # 2. 恢复原有依赖映射，避免串扰后续用例
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override


@pytest.fixture
def account(client):
    """返回账号创建工厂：走真实注册与登录接口，返回 (公开用户信息, Bearer 请求头)。"""

    def create_account(username: str | None = None):
        """注册并登录一个临时测试账号。"""
        credentials = {
            "username": username or f"test_{uuid4().hex}",
            "password": TEST_PASSWORD,
        }

        registered = client.post("/api/v2/auth/register", json=credentials)
        assert registered.status_code == 201, registered.text

        logged_in = client.post("/api/v2/auth/login", json=credentials)
        assert logged_in.status_code == 200, logged_in.text

        headers = {"Authorization": f"Bearer {logged_in.json()['access_token']}"}
        return registered.json(), headers

    return create_account


@pytest.fixture
def auth(account):
    """创建一个默认测试账号，直接返回 Bearer 请求头。"""
    _, headers = account()
    return headers


@pytest.fixture
def entry(client, auth):
    """为默认测试账号创建一条基础书架记录。"""
    response = client.post(
        "/api/v2/entries",
        headers=auth,
        json={"title": f"测试书_{uuid4().hex}", "author": "测试作者"},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def tag(client, auth):
    """为默认测试账号创建一个个人标签。"""
    response = client.post("/api/v2/tags", headers=auth, json={"name": "测试标签"})
    assert response.status_code == 201
    return response.json()
