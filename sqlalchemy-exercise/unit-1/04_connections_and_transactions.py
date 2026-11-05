from sqlalchemy import create_engine, text

# 本单元演示事务边界；先重置测试数据，保证连续运行输出一致。
engine = create_engine("sqlite:///unit04.db", echo=True)

# begin() 正常退出提交，异常退出回滚；建表和重置同属一个事务。
with engine.begin() as connection:
    connection.execute(
        text("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, content TEXT)")
    )
    connection.execute(text("DELETE FROM notes"))

with engine.connect() as connection:
    # connect() 不自动提交；写入后必须显式 commit()。
    connection.execute(
        text("INSERT INTO notes (content) VALUES (:content)"),
        {"content": "显式提交"},
    )
    print("提交前，事务是否存在：", connection.in_transaction())
    connection.commit()
    print("提交后，事务是否存在：", connection.in_transaction())

with engine.connect() as connection:
    contents = (
        connection.execute(
            text("SELECT content FROM notes WHERE content = :content"),
            {"content": "显式提交"},
        )
        .scalars()
        .all()
    )

print("新连接读到：", contents)


with engine.connect() as connection:
    # 退出 connect() 时未提交事务会回滚，新连接读不到这行。
    connection.execute(
        text("INSERT INTO notes (content) VALUES (:content)"),
        {"content": "未提交"},
    )
    print("未提交插入后，事务是否存在：", connection.in_transaction())

with engine.connect() as connection:
    content = connection.execute(
        text("SELECT content FROM notes WHERE content = :content"),
        {"content": "未提交"},
    ).scalar_one_or_none()

print("新连接读到未提交数据：", content)


with engine.connect() as connection:
    # rollback() 主动撤销当前事务，连接本身仍可继续使用。
    connection.execute(
        text("INSERT INTO notes (content) VALUES (:content)"),
        {"content": "主动回滚"},
    )
    connection.rollback()
    print("主动回滚后，事务是否存在：", connection.in_transaction())

with engine.begin() as connection:
    # 正常退出自动提交这一条插入。
    connection.execute(
        text("INSERT INTO notes (content) VALUES (:content)"),
        {"content": "begin 自动提交"},
    )

with engine.connect() as connection:
    rows = connection.execute(
        text("SELECT content FROM notes WHERE content IN (:rolled_back, :committed)"),
        {"rolled_back": "主动回滚", "committed": "begin 自动提交"},
    ).all()

print("回滚与自动提交核对：", rows)


try:
    # 异常会让 begin() 中的整组修改回滚。
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO notes (content) VALUES (:content)"),
            {"content": "整组回滚"},
        )
        raise RuntimeError("模拟业务失败")
except RuntimeError as error:
    print("捕获异常：", error)

with engine.connect() as connection:
    content = connection.execute(
        text("SELECT content FROM notes WHERE content = :content"),
        {"content": "整组回滚"},
    ).scalar_one_or_none()

print("异常后的新连接读取：", content)
