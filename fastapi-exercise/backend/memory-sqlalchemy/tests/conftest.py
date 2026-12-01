"""业务测试共用的测试库、外层事务和请求客户端。"""

import hashlib
import json
import os
from pathlib import Path
from threading import Lock
from uuid import uuid4

import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

# 必须先切换当前进程的配置，再首次导入应用，不能让 Engine 记住开发库。
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
RAW_URL = os.getenv("TEST_DATABASE_URL")
if not RAW_URL:
    raise RuntimeError("TEST_DATABASE_URL 不存在")
TEST_URL = make_url(RAW_URL)
if TEST_URL.get_backend_name() != "postgresql" or TEST_URL.database != "memory_v2_test":
    raise RuntimeError("测试只允许连接 PostgreSQL 的 memory_v2_test")
os.environ["DATABASE_URL"] = RAW_URL
os.environ["DATABASE_ECHO"] = "false"
os.environ["SECRET_KEY"] = "memory-v2-automated-tests-only-not-a-real-secret"
os.environ["CORS_ORIGINS"] = "http://localhost:5173,http://127.0.0.1:5173"

from fastapi.testclient import TestClient

from app.db import engine as application_engine
from app.deps import get_db
from app.main import app

PASSWORD = "test-only-password"


@pytest.fixture(scope="session")
def test_engine():
    """校验真实库名和迁移头，并检查整套测试没有遗留业务数据。"""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    engine = create_engine(TEST_URL, pool_pre_ping=True)

    def snapshot():
        """只读读取各表内容，用于核对测试前后完全一致。"""
        with engine.connect() as connection:
            connection.execute(text("SET TRANSACTION READ ONLY"))
            assert (
                connection.scalar(text("SELECT current_database()")) == "memory_v2_test"
            )
            head = ScriptDirectory.from_config(
                Config(str(ROOT / "alembic.ini"))
            ).get_current_head()
            assert (
                connection.scalar(text("SELECT version_num FROM alembic_version"))
                == head
            )
            rows = {
                table: tuple(
                    connection.scalars(
                        text(
                            f'SELECT row_to_json(t)::text FROM "{table}" AS t ORDER BY row_to_json(t)::text'
                        )
                    )
                )
                for table in (
                    "users",
                    "books",
                    "bookshelf_entries",
                    "tags",
                    "entry_tags",
                )
            }
            return {
                table: (
                    len(values),
                    hashlib.sha256(json.dumps(values).encode()).hexdigest(),
                )
                for table, values in rows.items()
            }

    before = snapshot()
    try:
        yield engine
    finally:
        try:
            assert snapshot() == before, "测试结束后业务表内容发生变化"
        finally:
            engine.dispose()


@pytest.fixture(autouse=True)
def forbid_application_connections():
    """漏装替代依赖时立即失败，禁止使用应用自己的连接池。"""

    def reject_connection(*_args, **_kwargs):
        """拦截意外连接，不在错误信息里回显 URL。"""
        raise AssertionError("测试必须通过 get_db 替代依赖使用隔离连接")

    event.listen(application_engine, "do_connect", reject_connection)
    try:
        yield
    finally:
        event.remove(application_engine, "do_connect", reject_connection)


@pytest.fixture
def db_connection(test_engine):
    """每个测试持有一个外层事务，所有请求结束后统一回滚。"""
    with test_engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            intact = transaction.is_active
            transaction.rollback()
            assert intact, "应用不应提交或回滚测试的外层事务"


@pytest.fixture
def client(db_connection):
    """请求各用独立 Session；串行共享测试事务，不支持并发请求。"""
    lock = Lock()

    def override_get_db():
        """用 SAVEPOINT 承接路由的 commit/rollback，保留外层事务。"""
        with (
            lock,
            Session(
                bind=db_connection,
                autoflush=False,
                join_transaction_mode="create_savepoint",
            ) as db,
        ):
            yield db

    previous = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        if previous is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous


@pytest.fixture
def account(client):
    """按需注册并登录，返回用户与 Bearer 请求头。"""

    def create_account(username=None):
        """通过真实认证接口建立一个测试账号。"""
        credentials = {
            "username": username or f"test_{uuid4().hex}",
            "password": PASSWORD,
        }
        registered = client.post("/api/v2/auth/register", json=credentials)
        assert registered.status_code == 201, registered.text
        logged_in = client.post("/api/v2/auth/login", json=credentials)
        assert logged_in.status_code == 200, logged_in.text
        return registered.json(), {
            "Authorization": f"Bearer {logged_in.json()['access_token']}"
        }

    return create_account


@pytest.fixture
def auth(account):
    """提供当前测试用户的认证头。"""
    return account()[1]


@pytest.fixture
def entry(client, auth):
    """通过接口创建当前测试的书架记录。"""
    response = client.post(
        "/api/v2/entries",
        headers=auth,
        json={"title": f"测试书_{uuid4().hex}", "author": "测试作者"},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def tag(client, auth):
    """通过接口创建当前测试的个人标签。"""
    response = client.post("/api/v2/tags", headers=auth, json={"name": "测试标签"})
    assert response.status_code == 201
    return response.json()
