# The Private Eye

## 问题背景（Problem to Solve）

CS50 的调试鸭再次失踪，你需要一位行踪神秘的侦探。在从邮务人员那里得到地址后，你来到侦探的书房。桌上留着下列数字，旁边压着一本 *The Adventures of Sherlock Holmes*（《福尔摩斯历险记》）。这些数字就是全部已知密码，不能先补出调查结果。

| 句子编号 | 起始字符位置 | 读取字符数 |
|---:|---:|---:|
| 14 | 98 | 4 |
| 114 | 3 | 5 |
| 618 | 72 | 9 |
| 630 | 7 | 3 |
| 932 | 12 | 5 |
| 2230 | 50 | 7 |
| 2346 | 44 | 10 |
| 3041 | 14 | 5 |

## 练习文件（Distribution Code）

[官方题页](https://cs50.harvard.edu/sql/psets/4/private/)给出 [private.zip](https://cdn.cs50.net/sql/2024/x/psets/4/private.zip)。本目录保留真实 `private.db` 与原样空白 starter [private.sql](private.sql)，校验值见 [sources.json](sources.json)。题页书房画为装饰，未复制入库。

## 密码背景（Background）

这是一种书本密码：第一个数选句子，第二个数选句子内开始位置，第三个数指定读取长度。字符位置从 **1** 开始，空格和标点也计入长度；必须按纸条给定的八组三元组顺序呈现。

官方用三个短句解释规则：`Quite so!`、`You have not observed.`、`And yet you have seen.`。例如三元组 `(2, 1, 8)` 从第二句第一个字符读取八个字符，得到 `You have`。这只是讲解例子，不是本题密码内容。

## 数据库结构（Schema）

`sentences` 每行是书中一个句子，共 5,647 行、2 列。

| 字段 | 含义 |
|---|---|
| `id` | 句子唯一编号，对应纸条第一列 |
| `sentence` | 完整句子文本，不可空 |

## 作答要求（Specification）

在 `private.sql` 写出解码和构造最终视图需要的**全部 SQL**：

- 最终视图名必须为 `message`。
- 只包含一列，列名必须为 `phrase`。
- 一行对应一组密码提取出的短语，总共 8 行，顺序与纸条一致；不要把所有短语拼成一行。
- 在一份全新的 `private.db` 上读取 `private.sql`，必须能完整重建该视图。
- 官方允许自由选择实现方法，允许新增辅助表并插入数据。如果使用辅助表，建表与插入也必须写进同一文件，不能依赖手工创建的外部状态。

实现路径开放不等于题目没有具体任务：原纸条、目标列和重建前提均已给定，不另设 AI 代选的秘密地点。此处不附解码 SQL 或最终短语。

## 提示（Advice）

SQLite 的 `SUBSTR` 接受文本、起始字符位置、长度三个参数；后两项也能来自列。使用规则可查 [SQLite 官方核心函数](https://www.sqlite.org/lang_corefunc.html#substr)。不需要 Python 解码、窗口函数或递归 CTE。

## 使用方式与自测（How to Test）

在本目录运行：

```sh
cp private.db private-work.db
sqlite3 -bail private-work.db < private.sql
sqlite3 -header -column private-work.db 'SELECT "phrase" FROM "message";'
sqlite3 private-work.db '.schema message'
```

交互使用时每个新连接先运行 `PRAGMA foreign_keys = ON;`。确认输出为 8 行、1 列，列名为 `phrase`，每段长度与纸条对应，顺序明确。只核对行数不能判断短语正确；请求检查时再核对完整内容。

重测“全新实例”可复制到另一个未用过的文件名；覆盖工作库前先退出连接。不要只在已经建立辅助表的库上测试。无需 check50 或 submit50。

## 来源与致谢（Acknowledgements）

小说文本来自公有领域作品 *The Adventures of Sherlock Holmes*。题目归 CS50 / Harvard University；本文件为中文整理，[课程许可](https://cs50.harvard.edu/sql/license/)，[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。
