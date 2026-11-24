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


async def sync_wait_in_coroutine(started_at: float) -> None:
    # 先让出一次调度权使并发任务 B 入队就绪，再观察无 await 的同步 SQL 如何卡住事件循环
    await asyncio.sleep(0)
    sync_database_wait(started_at)


async def async_wait(started_at: float) -> None:
    await asyncio.sleep(0)
    print(f"A：异步等待开始，{perf_counter() - started_at:.2f} 秒")
    await asyncio.sleep(2)
    print(f"A：异步等待结束，{perf_counter() - started_at:.2f} 秒")


async def other_task(started_at: float) -> None:
    print(f"B：其他任务开始，{perf_counter() - started_at:.2f} 秒")
    await asyncio.sleep(0.2)
    print(f"B：其他任务结束，{perf_counter() - started_at:.2f} 秒")


async def run_sync_case() -> None:
    print("=== 协程内直接跑同步数据库调用（阻塞事件循环）===")
    started_at = perf_counter()
    wait_task = asyncio.create_task(sync_wait_in_coroutine(started_at))
    other = asyncio.create_task(other_task(started_at))
    await wait_task
    await other


async def run_async_case() -> None:
    print("=== 协程内使用 await asyncio.sleep 对照（让出事件循环）===")
    started_at = perf_counter()
    wait_task = asyncio.create_task(async_wait(started_at))
    other = asyncio.create_task(other_task(started_at))
    await wait_task
    await other


if __name__ == "__main__":
    try:
        asyncio.run(run_sync_case())
        asyncio.run(run_async_case())
    finally:
        engine.dispose()
