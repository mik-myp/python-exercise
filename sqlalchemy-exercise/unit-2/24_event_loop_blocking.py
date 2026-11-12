import asyncio
from time import perf_counter

from db import engine
from sqlalchemy import text


def sync_database_wait(started_at: float) -> None:
    with engine.connect() as connection:
        print(f"A：同步数据库等待开始，{perf_counter() - started_at:.2f} 秒")
        connection.execute(
            text("SELECT pg_sleep(:seconds)"),
            {"seconds": 2},
        ).scalar_one()
        print(f"A：同步数据库等待结束，{perf_counter() - started_at:.2f} 秒")


async def async_wait() -> None:
    print("A：异步等待开始")
    # 在这里等待 2 秒，同时允许事件循环运行其他任务。
    await asyncio.sleep(2)
    print("A：异步等待结束")


async def other_task(started_at: float) -> None:
    print(f"B：其他任务开始，{perf_counter() - started_at:.2f} 秒")
    await asyncio.sleep(0.2)
    print(f"B：其他任务结束，{perf_counter() - started_at:.2f} 秒")


async def run_sync_case() -> None:
    print("=== 同步数据库调用 ===")
    started_at = perf_counter()
    sync_database_wait(started_at)
    other = asyncio.create_task(other_task(started_at))
    await other


async def run_async_case() -> None:
    print("=== asyncio.sleep 对照 ===")
    started_at = perf_counter()
    # 先创建两个任务，再等待它们完成。
    wait_task = asyncio.create_task(async_wait())
    other = asyncio.create_task(other_task(started_at))

    await wait_task
    await other


if __name__ == "__main__":
    try:
        asyncio.run(run_sync_case())
        asyncio.run(run_async_case())
    finally:
        engine.dispose()
