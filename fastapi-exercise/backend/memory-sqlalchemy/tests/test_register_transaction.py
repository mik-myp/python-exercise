"""验证写库接口在执行 db.commit() 后，仍能被外层事务完整回滚。"""

from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.deps import get_db
from app.main import app
from app.models import User


def test_register_commit_is_reverted_by_outer_rollback(test_engine):
    """注册接口提交后：同连接可见、其他连接不可见，外层回滚后测试库无残留。"""
    username = f"rollback_{uuid4().hex}"
    find_user = select(User.id).where(User.username == username)

    # 1. 在测试外层开启总事务，并把 get_db 替换成 SAVEPOINT 会话
    with test_engine.connect() as connection:
        outer_tx = connection.begin()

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
            # 2. 调用真实注册接口（路由内部会执行 db.commit()）
            with TestClient(app) as client:
                response = client.post(
                    "/api/v2/auth/register",
                    json={"username": username, "password": "test-password"},
                )

            assert response.status_code == 201
            assert set(response.json()) == {"id", "username"}

            # 3. 核对两层可见性：同连接能查到，但另开独立连接查不到（外层未提交）
            assert connection.scalar(find_user) == response.json()["id"]
            with test_engine.connect() as other_conn:
                assert other_conn.scalar(find_user) is None
        finally:
            # 4. 恢复依赖替换并回滚外层总事务
            if previous_override is None:
                app.dependency_overrides.pop(get_db, None)
            else:
                app.dependency_overrides[get_db] = previous_override
            outer_tx.rollback()

    # 5. 外层回滚后用全新连接确认数据库中没有残留该用户
    with test_engine.connect() as observer:
        assert observer.scalar(find_user) is None
