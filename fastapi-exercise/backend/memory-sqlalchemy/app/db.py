from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import DATABASE_ECHO, DATABASE_URL

# 1. 创建全局数据库连接池（Engine）：
#    - echo=DATABASE_ECHO：默认关闭 SQL 日志，排查慢查询时才在 .env 改为 true
#    - pool_pre_ping=True：每次从连接池借连接前先发一个轻量探活，防止 PostgreSQL 重启或空闲断连导致首个请求炸 500
engine = create_engine(DATABASE_URL, echo=DATABASE_ECHO, pool_pre_ping=True)


# 2. Session 工厂：每个 HTTP 请求从这里新建独立会话（类似一次数据库工作区），绝不全局共用同一个 Session
#    - autoflush=False：关闭每次查库前的自动临时刷盘，避免未准备好提交的半成品对象提前触发数据库报错
SessionLocal = sessionmaker(bind=engine, autoflush=False)

# 3. 统一数据库约束与索引的命名模板：
#    - PostgreSQL 自动生成的默认约束名不可预测，以后用 Alembic 回滚或删约束时找不到名字
#    - 固定模板后，例如 tags 表的 (user_id, name) 唯一约束会稳定命名为 uq_tags_user_id_name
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
