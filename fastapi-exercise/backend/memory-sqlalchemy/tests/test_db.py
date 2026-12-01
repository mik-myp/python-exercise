import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def test_database_connection():
    """确认测试连接实际使用 memory_v2_test。"""
    # 1. 读取测试配置，在连接前核对数据库类型和名称
    raw_url = os.getenv("TEST_DATABASE_URL")
    if not raw_url:
        raise RuntimeError("TEST_DATABASE_URL 不存在")

    test_url = make_url(raw_url)
    if (
        test_url.get_backend_name() != "postgresql"
        or test_url.database != "memory_v2_test"
    ):
        raise RuntimeError("本测试只允许连接 PostgreSQL 的 memory_v2_test")

    # 2. 创建独立 Engine，在只读事务中查询当前库名
    test_engine = create_engine(test_url)
    try:
        with test_engine.connect() as connection:
            connection.execute(text("SET TRANSACTION READ ONLY"))
            actual_database = connection.scalar(text("SELECT current_database()"))

        # 3. 核对查询结果，最后释放本次测试创建的连接池
        assert actual_database == "memory_v2_test"
    finally:
        test_engine.dispose()
