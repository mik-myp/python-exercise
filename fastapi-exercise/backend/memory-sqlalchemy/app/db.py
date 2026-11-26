import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# 按当前文件位置定位项目根目录的 .env，避免切换运行目录后读不到配置
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL 不存在")


# 全局数据库引擎（管理连接池）；开启 SQL 日志与连接探活
engine = create_engine(DATABASE_URL, echo=True, pool_pre_ping=True)


# Session 工厂；每个请求从这里创建独立会话，关闭自动 flush
SessionLocal = sessionmaker(bind=engine, autoflush=False)

# 统一约束与索引命名模板，确保 Alembic 迁移和回滚都能精准定位约束名
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """ORM 模型基类，挂载统一的元数据命名约定。"""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
