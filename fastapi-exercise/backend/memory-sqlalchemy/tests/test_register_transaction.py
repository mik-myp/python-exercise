"""直接核对提交前后可见性与外层回滚后的实际清理结果。"""

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_db
from app.main import app
from app.models import User


def test_register_commit_is_reverted_by_outer_rollback(test_engine):
    """接口 commit 后同连接可见、其他连接不可见，回滚后新连接也查不到。"""
    username = f"rollback_{uuid4().hex}"
    statement = select(User.id).where(User.username == username)

    # 1. 安装绑定外层事务的请求依赖，让接口的 commit 只释放 SAVEPOINT。
    with test_engine.connect() as connection:
        transaction = connection.begin()

        def override_get_db():
            """为单次请求建立使用 SAVEPOINT 的 Session。"""
            with Session(
                bind=connection, join_transaction_mode="create_savepoint"
            ) as db:
                yield db

        previous = app.dependency_overrides.get(get_db)
        app.dependency_overrides[get_db] = override_get_db
        try:
            with TestClient(app) as client:
                response = client.post(
                    "/api/v2/auth/register",
                    json={"username": username, "password": "test-password"},
                )
            assert response.status_code == 201
            assert set(response.json()) == {"id", "username"}
            assert connection.scalar(statement) == response.json()["id"]
            with test_engine.connect() as observer:
                assert observer.scalar(statement) is None
        finally:
            if previous is None:
                app.dependency_overrides.pop(get_db, None)
            else:
                app.dependency_overrides[get_db] = previous
            transaction.rollback()

    # 2. 换新连接检查真实数据库，不能只根据 rollback 方法调用就声称已清理。
    with test_engine.connect() as observer:
        assert observer.scalar(statement) is None
