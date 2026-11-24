import argparse
import runpy
from collections.abc import Sequence
from ipaddress import ip_address
from pathlib import Path

from sqlalchemy import Engine, inspect, select


def get_engine() -> Engine:
    from db import engine

    return engine

PRACTICE_TABLES = (
    "indexed_reading_notes",
    "indexed_reading_notes_not_book_id",
    "reading_notes",
    "books",
    "source_reading_notes",
    "rating_reading_notes",
    "base_reading_notes",
)


def reset_database(database_engine: Engine) -> None:
    refusal = "拒绝重置：仅允许本机 PostgreSQL 专用练习库 sqlalchemy_stage2。"
    url = database_engine.url
    if (
        url.get_backend_name() != "postgresql"
        or url.database != "sqlalchemy_stage2"
        or url.host not in {"localhost", "127.0.0.1", "::1"}
    ):
        raise SystemExit(refusal)
    with database_engine.begin() as connection:
        database_name, server_address = connection.exec_driver_sql(
            "SELECT current_database(), host(inet_server_addr())"
        ).one()
        if (
            database_name != "sqlalchemy_stage2"
            or server_address is None
            or not ip_address(server_address).is_loopback
        ):
            raise SystemExit(refusal)
        for table_name in PRACTICE_TABLES:
            connection.exec_driver_sql(f'DROP TABLE IF EXISTS public."{table_name}" CASCADE')


def create_relationship_tables(database_engine: Engine) -> None:
    from relationship_models import Book, ReadingNote, RelationshipBase

    RelationshipBase.metadata.create_all(
        database_engine,
        tables=[Book.__table__, ReadingNote.__table__],
    )


def create_intro_table(database_engine: Engine) -> None:
    from intro_models import BaseNote, IntroBase

    IntroBase.metadata.create_all(
        database_engine,
        tables=[BaseNote.__table__],
    )


def create_source_table(database_engine: Engine) -> None:
    from constraint_models import ConstraintBase, SourceNote

    ConstraintBase.metadata.create_all(
        database_engine,
        tables=[SourceNote.__table__],
    )


def prepare_loading_data(database_engine: Engine) -> None:
    from db import SessionLocal
    from relationship_models import Book, ReadingNote

    create_relationship_tables(database_engine)

    with SessionLocal() as session:
        for title in ("加载策略 A", "加载策略 B", "加载策略 C"):
            session.add(
                Book(
                    title=title,
                    notes=[
                        ReadingNote(content=f"{title[-1]}-1", rating=5),
                        ReadingNote(content=f"{title[-1]}-2", rating=4),
                    ],
                )
            )
        session.commit()


EXERCISES = {
    1: {"kind": "read", "title": "项目连接验证"},
    2: {"kind": "read", "title": "Session 连接验证"},
    3: {"kind": "create", "title": "基础单表"},
    4: {"kind": "write", "requires": {3}, "title": "基础单表写读"},
    5: {"kind": "create", "title": "CHECK 失败"},
    6: {"kind": "create", "title": "UNIQUE 失败"},
    7: {"kind": "create", "title": "ForeignKey 失败"},
    8: {"kind": "write", "requires": {7}, "title": "relationship 写读"},
    9: {"kind": "write", "requires": {7}, "title": "约束综合"},
    10: {"kind": "write", "requires": {7}, "title": "分次提交"},
    11: {"kind": "write", "requires": {7}, "title": "单事务"},
    12: {"kind": "write", "requires": {7}, "title": "调用方事务"},
    13: {"kind": "write", "requires": {7}, "title": "rollback 对象状态"},
    14: {"kind": "write", "requires": {7}, "title": "失败恢复查询"},
    15: {"kind": "baseline", "title": "加载策略数据基线"},
    16: {"kind": "read", "requires": {15}, "title": "selectinload"},
    17: {"kind": "read", "requires": {15}, "title": "joinedload"},
    18: {"kind": "read", "requires": {15}, "title": "加载策略选择"},
    19: {"kind": "read", "requires": {15}, "title": "EXPLAIN 基础观察"},
    20: {"kind": "write", "title": "索引选择性与执行计划"},
    21: {"kind": "read", "requires": {15}, "title": "ORM、Core 与 SQL 选型"},
    22: {"kind": "read", "requires": {15}, "title": "部分列与结果形状"},
    23: {"kind": "read", "title": "同步数据库等待"},
    24: {"kind": "read", "title": "事件循环中的同步等待"},
    25: {"kind": "write", "requires": {6}, "title": "PostgreSQL 冲突跳过"},
    26: {"kind": "write", "requires": {7}, "title": "书单业务事务综合"},
    27: {"kind": "read", "requires": {15}, "title": "书单加载与结果形状综合"},
    28: {"kind": "write", "requires": {7}, "title": "单书查询修改与独立验收"},
}


def has_loading_baseline_data(database_engine: Engine) -> bool:
    from db import SessionLocal
    from relationship_models import Book

    inspector = inspect(database_engine)
    if not (inspector.has_table("books") and inspector.has_table("reading_notes")):
        return False
    with SessionLocal() as session:
        return bool(
            session.scalars(
                select(Book).where(
                    Book.title.in_(("加载策略 A", "加载策略 B", "加载策略 C"))
                )
            ).first()
        )


def missing_prerequisites(number: int, database_engine: Engine) -> list[int]:
    inspector = inspect(database_engine)
    required_tables: dict[int, tuple[str, ...]] = {
        3: ("base_reading_notes",),
        6: ("source_reading_notes",),
        7: ("books", "reading_notes"),
    }
    missing: list[int] = []
    for prerequisite in EXERCISES[number].get("requires", set()):
        if prerequisite == 15:
            if not has_loading_baseline_data(database_engine):
                missing.append(15)
        elif not all(inspector.has_table(t) for t in required_tables[prerequisite]):
            missing.append(prerequisite)
    return missing


def show_status(database_engine: Engine) -> None:
    loading_data_ready = has_loading_baseline_data(database_engine)

    for number, exercise in EXERCISES.items():
        requirements = EXERCISES[number].get("requires", set())
        prerequisites_met = not missing_prerequisites(number, database_engine)
        print(
            f"{number:02d} {exercise['title']}："
            f"前置{'已满足' if prerequisites_met else '未满足'}；"
            f"依赖 {sorted(requirements) if requirements else '无'}"
        )
        if 15 in requirements and not loading_data_ready:
            print("   模块4加载数据未就绪，可运行：uv run python run_exercise.py 15")


def prepare_prerequisites(number: int, database_engine: Engine) -> None:
    from db import SessionLocal
    from intro_models import BaseNote

    for prerequisite in missing_prerequisites(number, database_engine):
        if prerequisite == 3:
            create_intro_table(database_engine)
        elif prerequisite == 6:
            create_source_table(database_engine)
        elif prerequisite == 7:
            create_relationship_tables(database_engine)
        elif prerequisite == 15:
            prepare_loading_data(database_engine)
        else:
            raise ValueError(f"未知前置脚本：{prerequisite}")

    if number != 4:
        return

    with SessionLocal() as session:
        has_base_notes = bool(session.scalars(select(BaseNote)).all())

    if not has_base_notes:
        with SessionLocal() as session:
            session.add(
                BaseNote(
                    book_title="基础单表基线",
                    content="运行入口准备的前置数据",
                )
            )
            session.commit()


def find_exercise_file(number: int) -> Path:
    pattern = f"{number:02d}_*.py"
    matches = list(Path(__file__).parent.glob(pattern))
    if len(matches) != 1:
        raise ValueError(f"脚本编号 {number:02d} 应唯一匹配一个文件：{matches}")
    return matches[0]


def run_script(number: int) -> None:
    path = find_exercise_file(number)
    print(f"运行 {path.name}")
    runpy.run_path(str(path), run_name="__main__")


def run_exercises(numbers: Sequence[int], *, reset: bool = False) -> None:
    database_engine = get_engine()
    try:
        if reset:
            reset_database(database_engine)

        for number in sorted(set(numbers)):
            prepare_prerequisites(number, database_engine)
            run_script(number)
    finally:
        database_engine.dispose()


def parse_exercises(value: str) -> list[int]:
    tokens = value.split(",")
    if tokens == ["all"]:
        return list(EXERCISES)
    if value == "list":
        for number, exercise in EXERCISES.items():
            print(f"{number:02d} {exercise['title']}")
        return []
    if value == "status":
        database_engine = get_engine()
        try:
            show_status(database_engine)
        finally:
            database_engine.dispose()
        return []

    numbers: list[int] = []
    for token in tokens:
        start, separator, end = token.partition("-")
        numbers.extend(range(int(start), int(end) + 1) if separator else [int(start)])

    unknown = set(numbers) - EXERCISES.keys()
    if numbers == [0]:
        return numbers
    if unknown:
        raise ValueError(f"未知脚本编号：{sorted(unknown)}")
    return numbers


def main() -> None:
    parser = argparse.ArgumentParser(description="阶段2练习的统一运行入口")
    parser.add_argument(
        "exercises",
        nargs="?",
        default="1-28",
        help="编号、逗号列表或范围，例如 15、15-18、1,3,4、all、list、status、0",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="先删除阶段2练习表；日常运行默认保留已有数据",
    )
    arguments = parser.parse_args()
    if arguments.reset and arguments.exercises in {"list", "status"}:
        parser.error("list 和 status 不接受 --reset")
    numbers = parse_exercises(arguments.exercises)

    if numbers == [0]:
        print("重置阶段2练习表")
        run_exercises([], reset=True)
        return

    if not numbers:
        return

    if arguments.reset and numbers == list(EXERCISES):
        print(f"完整重放：重置数据库后按 01 ～ {max(EXERCISES):02d} 执行")

    run_exercises(numbers, reset=arguments.reset)


if __name__ == "__main__":
    main()
