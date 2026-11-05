from sqlalchemy import create_engine, text

# 内存库适合观察 API 行为；脚本结束后数据不保留。
engine = create_engine("sqlite:///:memory:", echo=True)

with engine.connect() as connection:
    # text() 生成 SQLAlchemy 语句对象；:message 是绑定参数，不拼接值。
    result = connection.execute(
        text("SELECT :message AS content"),
        {"message": "你好，SQLAlchemy"},
    )

    row = result.one()
    print("整行：", row)
    print("按列名读取：", row.content)
    print("按位置读取：", row[0])

    # 以下临时 VALUES 结果用于观察 Result 的不同读取方式。
    result = connection.execute(
        text(
            "SELECT column1 AS name, column2 AS score "
            "FROM (VALUES ('小明', 80), ('小红', 95))"
        )
    )

    print("所有行：", result.all())
    # Result 会被读取消耗，第二次 all() 得到空列表。
    print("再次读取：", result.all())

    result = connection.execute(
        text("SELECT column1 AS score FROM (VALUES (80), (95))")
    )

    print("多行第一列：", result.scalars().all())

    # scalar_one() 严格要求恰好一行一列，适合读取单个聚合值。
    result = connection.execute(text("SELECT column1 AS score FROM (VALUES (80))"))

    print("单行单列：", result.scalar_one())
