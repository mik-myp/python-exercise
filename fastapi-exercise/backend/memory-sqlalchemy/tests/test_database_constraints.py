"""绕过接口层直写 PostgreSQL，验证数据库 CHECK/外键约束与失败后回滚恢复。"""

from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError, PendingRollbackError
from sqlalchemy.orm import Session

from app.models import Book, BookshelfEntry, Tag


@pytest.mark.parametrize(
    "invalid_values",
    [
        {"status": "invalid"},
        {"rating": 0},
        {"rating": 6},
        {"started_at": date(2026, 11, 3), "finished_at": date(2026, 11, 1)},
    ],
)
def test_check_constraints_and_rollback_recovery(db_connection, account, invalid_values):
    """违反数据库 CHECK 约束后 Session 进入失败态，必须显式 rollback 才能继续复用。"""
    user, _ = account()

    with Session(
        bind=db_connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    ) as db:
        # 1. 先插入一本合法书目，再故意写入一条违反 CHECK 约束的书架记录
        book = Book(title=f"constraint_{uuid4().hex}", author="测试作者")
        db.add(book)
        db.flush()

        db.add(BookshelfEntry(user_id=user["id"], book_id=book.id, **invalid_values))

        # 2. 提交时应被 PostgreSQL CHECK 约束拦截（SQLSTATE 23514）
        with pytest.raises(IntegrityError) as exc_info:
            db.commit()
        assert exc_info.value.orig.sqlstate == "23514"

        # 3. 回滚前继续查询会触发 PendingRollbackError
        with pytest.raises(PendingRollbackError):
            db.scalar(select(Tag.id))

        # 4. 显式 rollback 后 Session 恢复正常，可继续写入提交
        db.rollback()
        tag = Tag(user_id=user["id"], name="回滚恢复")
        db.add(tag)
        db.commit()
        assert db.get(Tag, tag.id) is not None


def test_foreign_key_constraint_rejects_missing_user(db_connection):
    """直接写入不存在的 user_id 时应被外键约束拦截（SQLSTATE 23503）。"""
    with Session(
        bind=db_connection,
        autoflush=False,
        join_transaction_mode="create_savepoint",
    ) as db:
        with pytest.raises(IntegrityError) as exc_info:
            db.execute(insert(Tag).values(user_id=str(uuid4()), name="孤儿标签"))

        assert exc_info.value.orig.sqlstate == "23503"
        db.rollback()
