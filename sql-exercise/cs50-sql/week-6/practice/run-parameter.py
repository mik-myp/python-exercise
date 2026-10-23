"""以只读连接执行学习者的一条参数查询；不包含题目答案或判题逻辑。"""

import json
import sqlite3
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 4:
        raise SystemExit("用法：python3 run-parameter.py 数据库 SQL文件 JSON参数对象")
    database = Path(sys.argv[1]).resolve(strict=True)
    statement = Path(sys.argv[2]).read_text(encoding="utf-8")
    parameters = json.loads(sys.argv[3])
    if not isinstance(parameters, dict):
        raise SystemExit("参数必须是 JSON 对象；键不带冒号。")
    connection = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)
    try:
        cursor = connection.execute(statement, parameters)
        if cursor.description is None:
            raise SystemExit("没有结果集；请确认作答已填写为单条查询。")
        print(" | ".join(column[0] for column in cursor.description))
        for row in cursor:
            print(json.dumps(row, ensure_ascii=False))
    finally:
        connection.close()


if __name__ == "__main__":
    main()
