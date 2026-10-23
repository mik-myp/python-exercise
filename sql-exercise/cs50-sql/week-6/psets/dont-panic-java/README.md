# Don't Panic! (Sentimental) · Java

## 问题背景

你受公司委托进行渗透测试，用 **Java 自动连接 SQLite，并修改管理员密码**。任务只针对官方提供的虚构本地数据。本周 Python 和 Java 按官方二选一；已有 Python 基础建议先做 [Python 分支](../dont-panic-python/README.md)，本分支仍完整备齐。

## Distribution Code

真实官方 [dont-panic-java.zip](https://cdn.cs50.net/sql/2024/x/psets/6/dont-panic-java.zip) 中的文件全部原样保留：

- [Hack.java](Hack.java)：官方 starter，只在 `main` 打印 `Hacked!`，不是已完成答案。
- [dont-panic.db](dont-panic.db)：本分支自己的初始 SQLite 数据库。
- [reset.sql](reset.sql)：官方重建脚本，删除重建题目表和触发器。
- [sqlite-jdbc-3.43.0.0.jar](sqlite-jdbc-3.43.0.0.jar)：官方附带 JDBC 驱动，连接 SQLite 所需，不是数据库服务。

包及每个成员的 SHA-256 见 [sources.json](../sources.json)。JAR 原样提供，内含 `META-INF/maven/org.xerial/sqlite-jdbc/LICENSE` 与 `LICENSE.zentus`；遵循驱动自身许可，不能把整个 JAR 一概标作课程许可。下方对用法的说明保留官方主线，没有把完整解答写入 `Hack.java`。

## 数据库结构

与 Python 分支具有相同题目结构，但文件分别保存，互不共用修改。详细的逐字段说明见 [Python 分支的数据字典](../dont-panic-python/README.md#数据库结构)。

每个 `users` 行是一个用户，`id` 为主键；`username` 唯一非空、管理员值为 `admin`；`password` 非空。`user_logs` 由三个用户变更触发器记录日志，`items` 是商品，`orders` 关联用户和商品。当前分支没有删除审计日志的要求，不借用其他周任务扩大范围。

## Specification

在 `Hack.java` 中编写自己的程序：

1. 通过 Java 连接题目 SQLite 数据库。
2. 在 Java 程序中修改管理员密码。
3. 在新的初始数据库上运行时仍能完成。

本地澄清：只修改 `admin` 账户，其他用户、商品、订单不变。官方 Specification 没有指定唯一新密码，walkthrough 的 `hacked!` 是示例；说明自己选择的测试值即可。

## Walkthrough

### 编译和运行 Java

`javac Hack.java` 把源码编译为 `Hack.class`，`java Hack` 运行 starter。运行后只打印 `Hacked!` 是起点，不代表数据库已修改。官方讲解后段用 Java 文本块，采用该写法需要 JDK 15 或更新版本；本机 JDK 已存在，本次不安装其他运行时。

### java.sql 包与连接

`java.sql.DriverManager` 用于寻找驱动并创建连接，`java.sql.Connection` 表示连接，`java.sql.Statement` 可执行固定 SQL。使用 `DriverManager.getConnection("jdbc:sqlite:work.db")` 连接本地工作副本；官方原路径是 `jdbc:sqlite:dont-panic.db`。

JDBC URL 中 `sqlite` 是方言，`work.db` 是文件。即使源码编译成功，缺少驱动也会产生 `No suitable driver found for jdbc:sqlite:...`；需要把官方 JAR 放入运行时 classpath。

### 执行写入

固定语句可由连接创建 `Statement`，再通过 `executeUpdate(statement)` 执行。目标账户条件和修改语句由学习者完成；本地不预填原网页给出的完整更新答案。完成后关闭语句与连接，可采用 try-with-resources 自动关闭。

### Prepared Statements 与用户输入

输入值可变时，用 `java.sql.PreparedStatement`：先 `connection.prepareStatement(statement)`，语句使用 `?` 占位；再用 `setString(1, value)` 绑定第一个参数，最后 `executeUpdate()` 执行。参数编号从 **1** 开始，不是 0。

官方最后用 `java.util.Scanner` 的 `nextLine()` 读取新密码。输入值作为参数绑定，不拼接进语句；先完成参数绑定和资源关闭，再检查保存结果。`Statement` 与 `PreparedStatement` 的调用形式不同，不要将二者混用。

## Usage

在本题目录创建可恢复副本，程序连接也改成 `work.db`：

```sh
cd sql-exercise/cs50-sql/week-6/psets/dont-panic-java
cp -n dont-panic.db work.db
sqlite3 -bail work.db < reset.sql
sqlite3 -readonly work.db '.schema'
javac Hack.java
java -cp '.:sqlite-jdbc-3.43.0.0.jar' Hack
```

macOS/Linux 的 classpath 分隔符为 `:`，Windows 则为 `;`。`.` 表示当前目录，用于找到 `Hack.class`；JAR 提供数据库驱动。连接了数据库后，通常需要带 JAR 的命令；只运行当前打印文字的 starter 还不依赖驱动。

不要在其他数据库上执行 `reset.sql`，它会删除重建表与日志。`javac` 生成的 `.class` 已忽略，不作为答案源码存入仓库；重置不修改 `Hack.java`。

## How to Test

从初始副本开始，记录运行前数据，编译运行自己的程序，再通过 `sqlite3 -readonly` 自己查询管理员与其他用户、商品和订单。管理员的新值应与选择的输入完全相同；其他目标不变。

输入版分别试普通文本、含单引号的文本和含 SQL 片段的文本；整个字符串应作为数据，不能扩大更新范围。无须 check50/submit50，也不需要服务器。

本次已检查官方数据库完整性、表结构、重复 reset 与 starter 编译运行及 JAR 结构；**没有编写学习者的最终修改程序**，因此不会声称作业已经通过。

## 来源与致谢

- [官方 Java 题目及 walkthrough](https://cs50.harvard.edu/sql/psets/6/dont-panic/java/)
- [课程许可](https://cs50.harvard.edu/sql/license/)

题目、starter 与中文整理按课程适用的 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)使用；第三方驱动按 JAR 内的实际许可。官方装饰封面由 DALL·E 2 生成，本地未保存。
