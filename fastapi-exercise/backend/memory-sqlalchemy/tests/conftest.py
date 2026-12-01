"""业务测试共用的测试库校验、外层事务回滚与请求客户端 fixture。"""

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

# 1. 在首次导入 app.* 之前读取并校验 TEST_DATABASE_URL，防止应用 Engine 连上开发库
ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

RAW_URL = os.getenv("TEST_DATABASE_URL")
if not RAW_URL:
    raise RuntimeError("TEST_DATABASE_URL 不存在")

TEST_URL = make_url(RAW_URL)
if TEST_URL.get_backend_name() != "postgresql" or TEST_URL.database != "memory_v2_test":
    raise RuntimeError("测试只允许连接 PostgreSQL 的 memory_v2_test")

# 2. 切换本进程配置后再导入应用对象，确保全局配置全部指向隔离测试环境
os.environ["DATABASE_URL"] = RAW_URL
os.environ["DATABASE_ECHO"] = "false"
os.environ["SECRET_KEY"] = "memory-v2-automated-tests-only-not-a-real-secret"
os.environ["CORS_ORIGINS"] = "http://localhost:5173,http://127.0.0.1:5173"

from fastapi.testclient import TestClient  # noqa: E402

from app.db import engine as application_engine  # noqa: E402
from app.deps import get_db  # noqa: E402
from app.main import app  # noqa: E402

PASSWORD = "test-only-password"

BUSINESS_TABLES = (
    "users",
    "books",
    "bookshelf_entries",
    "tags",
    "entry_tags",
)


@pytest.fixture(scope="session")
def test_engine():
    """会话级测试 Engine：启动前核对库名与迁移头，结束时确认业务表零残留。"""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    engine = create_engine(TEST_URL, pool_pre_ping=True)

    def read_db_snapshot() -> dict[str, tuple[int, str]]:
        """在只读事务中核对目标库、迁移版本并计算 5 张业务表的内容摘要。"""
        with engine.connect() as connection:
            # 1. 开启只读事务并核对实际数据库名
            connection.execute(text("SET TRANSACTION READ ONLY"))
            actual_db = connection.scalar(text("SELECT current_database()"))
            assert actual_db == "memory_v2_test"

            # 2. 核对测试库的 Alembic 版本已同步到本地最新迁移头
            expected_head = ScriptDirectory.from_config(
                Config(str(ROOT / "alembic.ini"))
            ).get_current_head()
            actual_head = connection.scalar(
                text("SELECT version_num FROM alembic_version")
            )
            assert actual_head == expected_head

            # 3. 逐表读取行内容并生成 (行数, SHA-256 摘要)，供测试前后比对
            summary: dict[str, tuple[int, str]] = {}
            for table in BUSINESS_TABLES:
                rows = tuple(
                    connection.scalars(
                        text(
                            f'SELECT row_to_json(t)::text FROM "{table}" AS t '
                            "ORDER BY row_to_json(t)::text"
                        )
                    )
                )
                digest = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
                summary[table] = (len(rows), digest)

            return summary

    # 1. 测试开始前采集一次基线快照
    before_snapshot = read_db_snapshot()
    try:
        yield engine
    finally:
        # 2. 全部测试结束后再次采集快照，确认没有脏数据残留，再释放连接池
        try:
            assert read_db_snapshot() == before_snapshot, "测试结束后业务表内容发生变化"
        finally:
            engine.dispose()


@pytest.fixture(autouse=True)
def forbid_application_connections():
    """禁止测试期间误用应用自身的连接池，漏装替代依赖时立即暴露。"""

    def reject_connection(*_args, **_kwargs):
        """拦截意外的数据库连接，不回显连接地址或密码。"""
        raise AssertionError("测试必须通过 get_db 替代依赖使用隔离连接")

    event.listen(application_engine, "do_connect", reject_connection)
    try:
        yield
    finally:
        event.remove(application_engine, "do_connect", reject_connection)


@pytest.fixture
def db_connection(test_engine):
    """为单条测试开启独立连接与外层事务，测试结束时统一回滚。"""
    with test_engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            # 确认路由没有意外提交或提前销毁测试持有的外层事务
            was_active = transaction.is_active
            transaction.rollback()
            assert was_active, "应用不应提交或回滚测试的外层事务"


@pytest.fixture
def client(db_connection):
    """为单条测试提供替换过 get_db 的 TestClient（仅支持串行请求）。"""
    lock = Lock()

    def override_get_db():
        """为每次请求创建独立 Session，用 SAVEPOINT 承接路由的 commit/rollback。"""
        with (
            lock,
            Session(
                bind=db_connection,
                autoflush=False,
                join_transaction_mode="create_savepoint",
            ) as db,
        ):
            yield db

    # 1. 保存已有映射（如有），安装测试依赖替换
    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        # 2. 测试结束后恢复原有映射，不污染其他用例
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override


@pytest.fixture
def account(client):
    """返回一个工厂函数，按需通过真实接口注册并登录测试账号。"""

    def create_account(username: str | None = None):
        """注册并登录一个新账号，返回 (公开用户信息, Bearer 请求头)。"""
        credentials = {
            "username": username or f"test_{uuid4().hex}",
            "password": PASSWORD,
        }

        # 1. 调真实注册接口创建用户
        registered = client.post("/api/v2/auth/register", json=credentials)
        assert registered.status_code == 201, registered.text

        # 2. 调真实登录接口换取访问令牌
        logged_in = client.post("/api/v2/auth/login", json=credentials)
        assert logged_in.status_code == 200, logged_in.text

        headers = {"Authorization": f"Bearer {logged_in.json()['access_token']}"}
        return registered.json(), headers

    return create_account


@pytest.fixture
def auth(account):
    """快速创建一个默认测试账号，直接返回 Bearer 请求头。"""
    _, headers = account()
    return headers


@pytest.fixture
def entry(client, auth):
    """为当前默认账号创建一条基础书架记录，供更新/删除/标签用例复用。"""
    response = client.post(
        "/api/v2/entries",
        headers=auth,
        json={"title": f"测试书_{uuid4().hex}", "author": "测试作者"},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def tag(client, auth):
    """为当前默认账号创建一个个人标签，供标签和关联用例复用。"""
    response = client.post("/api/v2/tags", headers=auth, json={"name": "测试标签"})
    assert response.status_code == 201
    return response.json()
