from time import perf_counter

from db import engine
from sqlalchemy import text


def main() -> None:
    with engine.connect() as connection:
        print("1. 准备让数据库等待 2 秒")
        started_at = perf_counter()

        statement = text("SELECT pg_sleep(:seconds)")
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
