import sqlite3
from datetime import datetime
from pathlib import Path

import sqlalchemy

# 约定：先进入 unit-1 再运行；相对路径因此指向本阶段目录。
print("当前工作目录：", Path.cwd())
print("脚本所在目录：", Path(__file__).resolve().parent)
print("SQLAlchemy 版本：", sqlalchemy.__version__)
db_path = Path("unit01.db")

# sqlite3 是 Python 自带驱动；这里先用它观察文件持久化，不引入 SQLAlchemy 抽象。
connection = sqlite3.connect(db_path)

connection.execute(
    "CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, content TEXT NOT NULL)"
)
connection.execute(
    "INSERT INTO notes (content) VALUES (?)",
    (datetime.now().isoformat(timespec="seconds"),),
)
connection.commit()

# 主动 close() 归还驱动连接；下面用新连接验证数据不依赖原连接对象。
connection.close()

with sqlite3.connect(db_path) as connection:
    rows = connection.execute(
        "SELECT id, content FROM notes ORDER BY id DESC"
    ).fetchall()
connection.close()

print("重新连接后读到：", rows)


print("数据库文件：", db_path)
print("文件是否存在：", db_path.exists())
