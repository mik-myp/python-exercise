"""验证 Alembic 配置可以正确读取带百分号编码参数的数据库连接地址。"""

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy.engine import make_url


def test_percent_encoded_database_url_in_offline_migration():
    """带 % 编码查询参数的 URL 在离线迁移（--sql）下不应触发 ConfigParser 插值报错。"""
    # 1. 给测试库 URL 加上 options=-csearch_path=public，构造包含 %3D 的真实连接串
    url = make_url(os.environ["TEST_DATABASE_URL"]).update_query_dict(
        {"options": "-csearch_path=public"}
    )
    raw_url = url.render_as_string(hide_password=False)
    assert "%" in raw_url

    # 2. 用离线模式生成建表 SQL（不连接、不修改数据库），验证 env.py 已转义百分号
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
