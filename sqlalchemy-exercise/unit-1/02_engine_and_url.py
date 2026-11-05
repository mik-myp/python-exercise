from sqlalchemy import create_engine

# 相对 SQLite URL 以当前工作目录为基准；在 unit-1 内运行，文件落在本阶段。
engine = create_engine("sqlite:///unit02.db", echo=True, echo_pool="debug")

print("URL：", engine.url)
print("数据库：", engine.url.database)
print("方言：", engine.dialect.name)
print("驱动：", engine.dialect.driver)
print("连接池类型：", type(engine.pool).__name__)
print("Engine 已创建，尚未调用 connect()")

# 第一次 connect() 才真正建立底层连接。
with engine.connect() as connection:
    result = connection.exec_driver_sql("SELECT 1")
    print("查询结果：", result.scalar_one())


print("第一次 with 已结束")

# 第二次连接会从连接池复用底层连接，而不是重新连数据库。
with engine.connect() as connection:
    result = connection.exec_driver_sql("SELECT 2")
    print("第二次查询结果：", result.scalar_one())

print("第二次 with 已结束")
# dispose() 清理当前 Engine 的连接池；普通短脚本末尾也可省略。
engine.dispose()
