"""直接核对写库接口提交前后的事务可见性与外层回滚效果。"""

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_db
from app.main import app
from app.models import User


def test_register_commit_is_reverted_by_outer_rollback(test_engine):
    """注册接口 commit 后：同连接可见、另一连接不可见，外层回滚后新连接也查不到。"""
    username = f"rollback_{uuid4().hex}"
    find_user_stmt = select(User.id).where(User.username == username)

    # 1. 手动开启外层连接和事务，把路由的 get_db 接到 SAVEPOINT 会话上
    with test_engine.connect() as connection:
        outer_transaction = connection.begin()

        def override_get_db():
            """为单次请求提供绑定外层连接并使用 SAVEPOINT 的 Session。"""
            with Session(
                bind=connection,
                autoflush=False,
                join_transaction_mode="create_savepoint",
            ) as db:
                yield db

        previous_override = app.dependency_overrides.get(get_db)
        app.dependency_overrides[get_db] = override_get_db
        try:
            # 2. 发起真实注册请求（路由内部会执行 db.commit()）
            with TestClient(app) as client:
                response = client.post(
                    "/api/v2/auth/register",
                    json={"username": username, "password": "test-password"},
                )

            assert response.status_code == 201
            assert set(response.json()) == {"id", "username"}

            # 3. 核对提交后的两层可见性：同连接能查到，另一连接（未提交外层事务）查不到
            assert connection.scalar(find_user_stmt) == response.json()["id"]
            with test_engine.connect() as observer:
                assert observer.scalar(find_user_stmt) is None
        finally:
            # 4. 恢复依赖替换，并回滚外层事务撤销本次注册写入
            if previous_override is None:
                app.dependency_overrides.pop(get_db, None)
            else:
                app.dependency_overrides[get_db] = previous_override
            outer_transaction.rollback()

    # 5. 外层回滚后用全新连接查库，确认测试库没有留下该用户
    with test_engine.connect() as observer:
        assert observer.scalar(find_user_stmt) is None
