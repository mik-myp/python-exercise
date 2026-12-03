"""验证 Alembic 配置可以正确处理带 % 编码查询参数的数据库 URL。"""

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy.engine import make_url


def test_percent_encoded_database_url_in_offline_migration():
    """包含 % 编码参数的 URL 在离线迁移（--sql）下不应触发 ConfigParser 插值报错。"""
    # 1. 给测试库 URL 附带 options 查询参数，构造含 %3D 的真实连接字符串
    url = make_url(os.environ["TEST_DATABASE_URL"]).update_query_dict(
        {"options": "-csearch_path=public"}
    )
    raw_url = url.render_as_string(hide_password=False)
    assert "%" in raw_url

    # 2. 离线生成升级 SQL（不连库、不改库），验证 alembic/env.py 已完成 % 转义
    project_root = Path(__file__).resolve().parent.parent
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=project_root,
        env={**os.environ, "DATABASE_URL": raw_url},
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )

    assert result.returncode == 0
    assert "CREATE TABLE bookshelf_entries" in result.stdout
    assert "CREATE TABLE reading_notes" in result.stdout
