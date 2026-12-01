"""迁移配置的 URL 编码兼容性。"""

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy.engine import make_url


def test_percent_encoded_database_url_in_offline_migration():
    """带百分号编码的连接参数可被 Alembic 读取，离线运行不改数据库。"""
    url = make_url(os.environ["TEST_DATABASE_URL"]).update_query_dict(
        {"options": "-csearch_path=public"}
    )
    raw_url = url.render_as_string(hide_password=False)
    assert "%" in raw_url
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=Path(__file__).resolve().parent.parent,
        env={**os.environ, "DATABASE_URL": raw_url},
        capture_output=True,
        check=False,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0
    assert "CREATE TABLE bookshelf_entries" in result.stdout
