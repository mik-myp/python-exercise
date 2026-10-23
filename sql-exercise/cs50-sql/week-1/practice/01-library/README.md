# 图书馆：作品与作者

本套为 **AI 原创中文练习**，共 8 题；情境、固定数据和题目均为原创，不是官方 Psets 翻译。图书、作者是两个独立对象；合作署名把二者连接。同名作者、同名作品均可能是不同对象。这里关注“哪些作品属于一个集合”和“一部作品有哪些署名组合”的区别。

## 建库与运行

每套题组使用各自目录内的独立 `practice.db`，不要共用其他套或官方 Psets 的数据库。先在仓库根目录运行：

```sh
cd sql-exercise/cs50-sql/week-1/practice/01-library
sqlite3 -bail practice.db < setup.sql
sqlite3 -bail practice.db < self-test.sql
```

`setup.sql` 是已给定的建表和插入数据脚手架，不要求学习者设计表或先学写入语句。**再次运行会删除并重建本题组同名表、重置固定数据；不会改动任何 `.sql` 作答文件。** 请只在本题组独立练习库运行。

先阅读下方结构及逐题要求，再在对应编号文件的空白处作答。每题通常一条查询；01-library 第 1 题与 02-course-enrollment 第 1 题分别要求两条独立对照查询，其余题一条即可。当前套的例外以逐题正文为准。

运行已写好的答案，例如第 1 题（两条对照时会连续显示两个结果）：

```sh
sqlite3 -bail -header -column practice.db < 1.sql
```

查看输入表结构可以运行：

```sh
sqlite3 -bail practice.db '.schema'
```

使用交互终端时，每个新连接先执行 `PRAGMA foreign_keys = ON;`。上方 setup/self-test 已各自启用外键。无需 check50 或 submit50。

## 数据字典与关系

books 与 authors 通过 authorship 构成多对多关系；一本书可以零署名或多人署名，一位作者可以零本或多本作品。署名关系中的两个外键均不可为 NULL。

不同表的同名字段需按所属表区分，以数字 ID 表示对象身份；查询输出可以包含重名行，不能仅因显示名称相同便合并对象。未指定的额外条件不要自行添加。表中未专门说明可空的列均不可空（主键 ID 作为身份不得缺失）；主键及外键已由脚手架给定。

### `authors`

`id`：作者身份；`name`：显示姓名，允许重名；`country`：国家代码，NULL 表示未记录。

固定规模：6 行、3 列。

### `books`

`id`：作品身份；`title`：书名，允许同名；`published_year`：出版年，NULL 表示未知。

固定规模：9 行、3 列。

### `authorship`

`book_id`、`author_id`：一条有效署名关系，两列合起来唯一；没有可空外键。

固定规模：12 行、2 列。

## 作答要求

本题组第 1 题需要两条查询；其余每题一条。下列每题已说明一行的含义、输出列及顺序、边界与排序；无需使用 CTE、窗口函数、视图或 ORM。

### 第 1 题：作品成员名单与两种实现

找出有作者 id = 2（Omar Reed）署名的作品。每行代表一部作品，同一作品只能出现一次。列依次为 books.id AS book_id、title、published_year；不按出版年筛选，未知年份照常保留。按 book_id 升序，无数量上限。请在本文件写两条独立查询：第一条用子查询做成员筛选，第二条用连接表达同一需求；两条都要符合相同输出要求。

作答文件：[1.sql](1.sql)。

### 第 2 题：完整署名明细

列出全部有效署名关系。每行代表一部作品与一位作者的配对，合作作品应有多行；没有署名的书不出现。列依次为 books.id AS book_id、title、authors.id AS author_id、authors.name AS author_name。保留重名对象，不按年份或国家筛选（未知值不排除）。先按 book_id 升序，再按 author_id 升序，无数量上限。

作答文件：[2.sql](2.sql)。

### 第 3 题：有美国作者的作品

找出至少有一位作者 country = 'US' 的作品。每行代表一个 book_id，合作署名不能造成重复。列依次为 books.id AS book_id、title；country 为 NULL 的作者不能据此认定来自 US，但同书其他符合条件的作者仍有效。出版年不限制。按 book_id 升序，无数量上限。

作答文件：[3.sql](3.sql)。

### 第 4 题：两位指定作者共同署名

找出作者 id = 2 与作者 id = 3 都有署名的同一部作品。每行代表一部作品，不能把同书名但不同 book_id 的书当作同书，也不能用作者姓名代替身份。列依次为 books.id AS book_id、title；不限制出版年，NULL 年份保留。按 book_id 升序，无数量上限。

作答文件：[4.sql](4.sql)。

### 第 5 题：有一位而没有另一位

找出有作者 id = 3 署名、但没有作者 id = 2 署名的作品。每行代表一个 book_id，书名不能充当集合身份。列依次为 books.id AS book_id、title、published_year。未知出版年保留，不额外限制年份；同名作品分别处理。按 book_id 升序，无数量上限。

作答文件：[5.sql](5.sql)。

### 第 6 题：包含零作品的作者统计

统计每位作者署名的不同作品数。每行代表一位作者，必须包括没有任何署名记录的作者，其作品数为 0；同名作者分开统计。列依次为 authors.id AS author_id、name AS author_name、作品数 AS book_count。出版年及国家为 NULL 不影响统计。先按 book_count 降序，再按 author_id 升序，无数量上限。

作答文件：[6.sql](6.sql)。

### 第 7 题：近期作品达到门槛的作者

只统计 published_year 至少为 2021 的作品，找出此范围内至少有 2 部不同作品的作者。每行代表一位作者，NULL 年份不属于此范围；同名作者分开。列依次为 authors.id AS author_id、name AS author_name、范围内作品数 AS recent_book_count。先按 recent_book_count 降序，再按 author_id 升序，无数量上限。

作答文件：[7.sql](7.sql)。

### 第 8 题：未记录署名的作品

找出没有任何 authorship 记录的作品。每行代表一部作品；“未记录署名”不等于有署名但作者 country 为 NULL。列依次为 books.id AS book_id、title、published_year；不限制年份，未知年份保留。按 book_id 升序，无数量上限。

作答文件：[8.sql](8.sql)。

## 输入自测与结果规模

`self-test.sql` 可独立运行且可重复运行，不依赖先运行其他检查脚本。**它不能判题**：只验证输入库结构、固定行数、空值数量、数据库与外键完整性，不读取 `1.sql`～`8.sql`，也不包含题目答案查询。成功时首个结果为 `ok|17`（`input_check|passed_checks`），随后逐表输出 `table_name|expected_columns|expected_rows|actual_rows`。失败会触发约束错误或 SQL 错误；`-bail` 让命令立即停止，应先核对当前路径、练习库和 setup。

| 表 | expected_columns | expected_rows | actual_rows（完整输入库） |
|---|---:|---:|---:|
| `authors` | 3 | 6 | 6 |
| `books` | 3 | 9 | 9 |
| `authorship` | 2 | 12 | 12 |

以下仅为固定数据上经本地验证的预计结果规模，不是答案；同样行列数不能证明正确。完整结果、列名、重复次数和必要排序仍需检查。两条对照查询分别列出规模。

| 题号 | 预计行数 | 预计列数 |
|---|---:|---:|
| 1（第 1 条） | 3 | 3 |
| 1（第 2 条） | 3 | 3 |
| 2 | 12 | 4 |
| 3 | 3 | 2 |
| 4 | 1 | 2 |
| 5 | 2 | 3 |
| 6 | 6 | 3 |
| 7 | 3 | 3 |
| 8 | 1 | 3 |

## 检查与继续练习

可以每天只写少量题，也可以按题号请求检查。当前套按“检查 → 自己修改 → 再检查”循环，当前套 8 题均无正确性问题后再进入下一套；可选优化建议不阻止通过。检查意见直接在对话反馈，AI 不覆盖你的作答、不生成 review.md。需要帮助时先给思路与提示，不提前解答。

## 知识范围与来源

知识对齐 [CS50 SQL Week 1 官方笔记](https://cs50.harvard.edu/sql/notes/1/) 的关系、子查询、JOIN、集合与分组，并衔接 Week 0 的筛选、聚合与排序。官方课程归 CS50 / Harvard University；本题组未复制官方题目或数据。建表、插入固定数据及自测断言仅是运行脚手架。
