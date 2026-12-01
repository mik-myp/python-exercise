"""绕过请求模型直写 PostgreSQL，验证约束和失败后的显式回滚。"""

from datetime import date
from uuid import uuid4

import pytest
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError, PendingRollbackError
from sqlalchemy.orm import Session

from app.models import Book, BookshelfEntry, Tag


@pytest.mark.parametrize(
    "values",
    [
        {"status": "invalid"},
        {"rating": 0},
        {"rating": 6},
        {"started_at": date(2026, 11, 3), "finished_at": date(2026, 11, 1)},
    ],
)
def test_check_constraints_require_rollback(db_connection, account, values):
    """真实 CHECK 失败使 Session 进入失败态，回滚后能继续提交。"""
    user, _ = account()
    with Session(bind=db_connection, join_transaction_mode="create_savepoint") as db:
        book = Book(title=f"constraint_{uuid4().hex}", author="测试")
        db.add(book)
        db.flush()
        db.add(BookshelfEntry(user_id=user["id"], book_id=book.id, **values))
        with pytest.raises(IntegrityError) as error:
            db.commit()
        assert error.value.orig.sqlstate == "23514"
        with pytest.raises(PendingRollbackError):
            db.scalar(select(Tag.id))
        db.rollback()
        tag = Tag(user_id=user["id"], name="回滚后可继续")
        db.add(tag)
        db.commit()
        assert db.get(Tag, tag.id) is not None


def test_foreign_key_constraint(db_connection):
    """不存在的归属不能通过直接 SQL 写入。"""
    with Session(bind=db_connection, join_transaction_mode="create_savepoint") as db:
        with pytest.raises(IntegrityError) as error:
            db.execute(insert(Tag).values(user_id=str(uuid4()), name="没有用户"))
        assert error.value.orig.sqlstate == "23503"
        db.rollback()
