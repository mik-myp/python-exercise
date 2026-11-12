from time import perf_counter

from db import engine
from sqlalchemy import text


def main() -> None:
    with engine.connect() as connection:
        print("1. 准备让数据库等待 2 秒")
        started_at = perf_counter()

        # 在这里构造 SELECT pg_sleep(:seconds) 语句。
        statement = text("SELECT pg_sleep(:seconds)")
        # 在这里执行语句，绑定 seconds=2，并用 scalar_one() 读取唯一值。
        result = connection.execute(statement, {"seconds": 2})
        value = result.scalar_one()
        print(value)

        elapsed = perf_counter() - started_at
        print(f"2. 数据库等待结束，约 {elapsed:.2f} 秒")
        print("3. 后续任务现在开始")


if __name__ == "__main__":
    try:
        main()
    finally:
        engine.dispose()
