# Week 5 · Optimizing（索引、事务与并发）复习讲义

最近更新：2026-11-20

查询结果正确但执行方式不同，该观察什么？多条写入必须一起成功或失败，又该由什么保证？本周分开学习索引与访问计划、事务与失败恢复；两条主线分别见[索引与访问计划](#1-数据模型与观察方法)和[事务与失败恢复](#5-事务与-acid)。需要先会 [Week 1 的多表查询](../../week-1/notes/note.md)和 [Week 3 的写入](../../week-3/notes/note.md)。

索引用 SQLite 课堂 `movies.db` 的副本；事务用 `bank.db` 的副本。复制方式和各段状态见[课堂源码说明](../lecture-source/README.md)。

## 课堂主线

### 1. 数据模型与观察方法

基本语法形态：

```text
EXPLAIN QUERY PLAN
SELECT ...;
```


`movies` 一行一部电影，`people` 一行一个人，`stars` 一行一个“人物出演电影”的关系。同名不代表同一个对象；查询路径沿 `id` 建立身份。先确认这些粒度，才能判断索引是在帮助哪一个查找条件。

<a href="images/imdb-relationships.jpg"><img src="images/imdb-relationships.jpg" alt="人物与电影为多对多关系，电影可有关联评分" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

观察访问策略用：

```sql
EXPLAIN QUERY PLAN
SELECT *
FROM "movies"
WHERE "title" = 'Cars';
```

`EXPLAIN QUERY PLAN` 返回查找路径说明，不是电影列表，也不会给出目标 SELECT 的实测耗时。先识别本周会见到的两类关键词，再分别核对结果、计划与时间：

| 计划关键词 | 当前需要读出的信息 |
|---|---|
| `SCAN movies` | 扫描 `movies`，逐行判断条件 |
| `SEARCH movies USING INDEX title_index (...)` | 借助命名索引按括号中的条件定位候选行 |

这些是典型文本形态，不是本次运行日志，也不是所有 SCAN 都不使用索引；具体节点还要读完整计划。索引前后应分开观察“语义是否不变”和“访问方式是否改变”：

| 证据 | 回答什么 | 不能单独证明什么 |
|---|---|---|
| 实际 SELECT 结果 | 返回了哪些电影 | 为何采用某种查找路径 |
| 执行计划 | 准备扫描或搜索哪些表、索引 | 端到端实测耗时 |
| 计时 | 这次运行花了多久 | 其他缓存、数据量下都更快 |

只有在条件、数据与结果口径可比时，才能把计划变化与索引联系起来；一次时间差还可能来自缓存或机器负载。

### 2. 单列索引

基本语法形态：

```text
CREATE INDEX 索引名
ON 表名 (列);
```


```sql
CREATE INDEX "title_index"
ON "movies" ("title");
```

创建后，按标题查找可能从扫描整表变为按 `title_index` 搜索。索引提供的是另一条访问路径，不参与业务条件判断，因此不保证标题唯一，不改变符合条件的记录集合，也不保证没有 `ORDER BY` 时的输出顺序。

<a href="images/title-index-row-locations.jpg"><img src="images/title-index-row-locations.jpg" alt="按电影标题排序的索引条目通过编号指回原始记录" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

删除索引后，执行计划会回到当前 schema 可用的访问方式；索引对象消失，表中的业务数据不随之删除：

```sql
DROP INDEX "title_index";
```

### 3. 复合索引与覆盖索引

复合与部分索引形态：

```text
CREATE INDEX 索引名
ON 表名 (列1, 列2, ...)
[WHERE 部分索引条件];
```


查找 Tom Hanks 出演的电影：

```sql
SELECT "title"
FROM "movies"
WHERE "id" IN (
    SELECT "movie_id"
    FROM "stars"
    WHERE "person_id" = (
        SELECT "id"
        FROM "people"
        WHERE "name" = 'Tom Hanks'
    )
);
```

标量子查询沿用课堂演示。本库用于该示例的姓名对应一个 ID；真实数据若重名，先确认具体人物编号，或明确查询多个候选人时改用 `IN`，见 [Week 1 子查询](../../week-1/notes/note.md#4-子查询与-in)。

可分别给常用条件建索引：

```sql
CREATE INDEX "person_index" ON "stars" ("person_id");
CREATE INDEX "name_index" ON "people" ("name");
```

沿嵌套查询从内向外看，要做三次身份转换：`name → person_id → movie_id → title`。因此姓名索引帮助找到人物，`stars.person_id` 索引帮助找到出演关系；但中层还要从这些关系里取出 `movie_id`。

**复合索引**按列的先后顺序组织多列。把中层需要的 `person_id` 和 `movie_id` 放进同一索引，就可以既按人物定位，又从索引取得待返回的电影编号。替换原单列索引时先删同名对象：

```sql
DROP INDEX "person_index";
CREATE INDEX "person_index" ON "stars" ("person_id", "movie_id");
```

对这条中层查询而言，所需列都在索引里，因此它是该查询的**覆盖索引**，可避免为其他列回表。覆盖不是另一种独立建表语法，也不表示这个索引覆盖所有查询；加选索引中没有的字段，条件就变了。

`(person_id, movie_id)` 适合当前“按人物找电影”的方向；改成按电影查人物，要重新评估列顺序和计划，不能只把同一对列倒过来理解。外键声明也不会自动为引用列建立普通索引。

### 4. 索引代价、部分索引与 `VACUUM`

索引通常使用 B-tree 组织。导航节点把查找引向相应区段，避免从第一行逐行扫描；这解释了查找可能更快，也解释了维护索引需要额外工作：

<a href="images/btree-title-sections.jpg"><img src="images/btree-title-sections.jpg" alt="索引导航节点按标题范围指向不同分区" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

代价包括：

- 索引占用额外空间；
- `INSERT`、`UPDATE`、`DELETE` 涉及索引列时要维护结构；
- 覆盖索引更宽，空间和维护成本也可能更高；
- 给每列都建索引会增加空间和写入成本；是否改善查询，要看访问条件和实际计划，不能仅按索引数量判断。

部分索引只保存满足条件的行：

```sql
CREATE INDEX "recents"
ON "movies" ("title")
WHERE "year" = 2023;
```

它可服务 SQLite 能判定只查询 `year = 2023` 的语句。若还要返回索引里没有的列，数据库可回表读取，而不是必须放弃该索引。`year = 1998` 不满足该索引的条件；是否采用索引以执行计划为准，不能只凭索引已创建就断定会使用。

删除索引或数据后，闲置页可能留在库文件中供后续复用，文件大小不一定立即缩小：

```sql
DROP INDEX "person_index";
VACUUM;
```

`VACUUM` 重建并压实文件，适合回收较多闲置空间；它不是每次 `DELETE` 的必需步骤，也不等同于安全擦除或备份压缩。它改变的是文件布局，不改变查询语义。

### 5. 事务与 ACID

事务书写顺序：

```text
BEGIN TRANSACTION;
-- 相关写入语句
COMMIT;
```


`bank.db` 的 `accounts` 表带非负余额约束。一次转账包含加款和扣款两部分；如果两条更新分别提交，第二条失败时第一条仍可能留下，因此应作为一个工作单元：

```sql
BEGIN TRANSACTION;

UPDATE "accounts"
SET "balance" = "balance" + 10
WHERE "id" = 2;

UPDATE "accounts"
SET "balance" = "balance" - 10
WHERE "id" = 1;

COMMIT;
```

<a href="images/bank-transfer-balances.jpg"><img src="images/bank-transfer-balances.jpg" alt="Alice 初始余额 10，Bob 初始余额 20，Charlie 余额 30；Alice 向 Bob 转账 10" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

| ACID | 关注点 |
|---|---|
| Atomicity | 这笔业务要么整体提交，要么整体回滚 |
| Consistency | 约束和业务规则不被破坏 |
| Isolation | 其他连接不直接看到半成品事务 |
| Durability | 成功提交后的结果可按持久化配置重新读取 |

这里的约束只禁止负余额；显式事务为多条更新提供统一的提交或回滚边界，但不会自动发现“转错对象”或“目标账户不存在”。应用仍要确认两条更新确实命中预期账户。

| 时刻 | 当前连接 | 其他独立连接 |
|---|---|---|
| 更新后、未提交 | 能读取自己的变更 | 不读取本事务的未提交值 |
| `ROLLBACK` 后 | 恢复到本事务前的余额 | 本次转账没有提交 |
| `COMMIT` 后 | 读到提交后的余额 | 在适用的新读取中可读到提交值 |

表格按常规独立连接说明。读者已开启的快照或锁等待，仍受日志模式和事务状态影响。

### 6. 报错后必须处理事务

接着运行这段前，先完成上一段转账；Alice 的余额已由 10 变为 0，再扣 10 才会触发 `CHECK`。若从原始副本单独观察，先建立这个起始状态。请在同一 `sqlite3` 会话中分段执行，看到预期错误后继续输入 `ROLLBACK`：

```sql
BEGIN TRANSACTION;

UPDATE "accounts"
SET "balance" = "balance" + 10
WHERE "id" = 2;

UPDATE "accounts"
SET "balance" = "balance" - 10
WHERE "id" = 1; -- 预期 CHECK 错误

ROLLBACK;
```

按本节给出的起点推导，Alice 为 0、Bob 为 30；下面是当前连接在各步能看到的值，不是另一轮服务器实测日志：

| 步骤 | Alice | Bob | 含义 |
|---|---:|---:|---|
| 进入本次事务 | 0 | 30 | 上一笔转账已提交 |
| Bob 加 10 成功 | 0 | 40 | 变化尚未提交 |
| Alice 减 10 报 CHECK 错误 | 0 | 40 | 失败语句未留下负余额，前一条加款仍在事务内 |
| 显式 `ROLLBACK` | 0 | 30 | 撤回本次事务中的加款 |

SQLite 默认 `ABORT` 冲突策略通常只撤销当前失败语句，不自动撤回同一事务里之前成功的语句。因此报错后不能直接 COMMIT，否则可能留下只有加款的半笔转账。`ROLLBACK` 撤销的是这次 BEGIN 之后的未提交变化，不会撤销上一笔已经成功提交的转账；结束后再从独立连接核对余额。

### 7. 多连接、锁与竞态

**并发**是多个连接交错处理操作；**竞态**是业务根据共享数据作决定，结果却取决于交错顺序。两个连接同时读取同一余额，再各自基于旧值扣款，可能造成超扣或总额不一致；问题发生在“读取、判断、写入”之间被另一个连接插入了操作。

下面只观察锁的阻塞，不用它证明完整的并发扣款方案。按本节限定的 rollback journal 模式，让两个客户端打开同一个专用练习副本；A 先执行：

```sql
BEGIN EXCLUSIVE TRANSACTION;
```

保持 A 的事务未结束，再在连接 B 中尝试读取：

```sql
SELECT "id", "balance"
FROM "accounts"
ORDER BY "id";
```

B 此时可能等待，或达到本客户端的等待期限后报 `database is locked`。这次尝试没有得到可解释为“空列表”的业务结果。回到 A 释放锁：

```sql
ROLLBACK;
```

再回 B 重试同一条 SELECT，就可继续读取。按时序核对：

| 时点 | 连接 A | 连接 B |
|---|---|---|
| A 已执行 BEGIN EXCLUSIVE | 持有排他事务 | 尚未发出查询 |
| B 尝试查询，A 尚未结束 | 继续持有锁 | 等待或报锁错误，未取得业务结果 |
| A 执行 ROLLBACK | 事务结束，释放锁 | 可重新尝试查询 |

锁会让操作等待或失败；它没有替应用决定应不应该转账、重试哪些步骤。事务应尽量短，重试应重新处理完整业务动作，不能跳过失败语句后继续拼接结果。WAL 的读写并行规则不同，不能把这里的 EXCLUSIVE 现象直接推广到其他日志模式或数据库。

创建索引、转账和 `VACUUM` 会改动数据库，必须在副本实验；锁与回滚涉及同一副本的事务状态。这里观察的是 SQLite 的锁；要理解 PostgreSQL 的两会话行为，按[路线 S7 的并发前置](../../../../学习路线.md#s7--agent-与工作流先手写状态机再-langgraph)在 PostgreSQL 中再做观察。

### 8. 优化语句书写顺序

| 语句 | 书写顺序 |
|---|---|
| `EXPLAIN QUERY PLAN` | 前缀 → 要观察的 `SELECT / INSERT / UPDATE / DELETE` |
| `CREATE INDEX` | 索引名 → `ON` 表 → 括号内索引列 → 可选 `WHERE` |
| `DROP INDEX` | `DROP INDEX` → 索引名 |
| 成功事务 | `BEGIN` → 相关写入 → `COMMIT` |
| 失败事务 | `BEGIN` → 尝试写入 → 显式 `ROLLBACK` |
| 锁演示 | 一个连接 `BEGIN EXCLUSIVE` → 另一连接尝试操作 → 原连接提交或回滚 |

`VACUUM` 不能在打开的事务中执行，因为它需要重建整个数据库文件，而不是只更新一条记录。

## 方法选择速查


### 1. 先读题四问

```text
查询或写入语义是否已经正确？
瓶颈在查找路径、空间维护，还是业务写入边界？
访问条件是什么，需要哪些列？
操作是否可能与其他连接交错？
```

### 2. 选择主结构

```text
A. 观察访问策略 → EXPLAIN QUERY PLAN
B. 等值或范围查找某列 → 单列索引
C. 常用组合条件 → 复合索引，注意列顺序
D. 查询所需列都能来自索引 → 覆盖索引
E. 只服务固定子集 → 部分索引
F. 文件闲置空间过多 → VACUUM
G. 多个写入必须同成败 → BEGIN ... COMMIT
H. 事务中途失败 → 显式 ROLLBACK 或明确失败策略
I. 多连接读写共享数据 → 设计事务边界、锁等待与重试
```

### 3. 易混判断

| 容易混淆 | 判断标准 |
|---|---|
| `SCAN` vs `SEARCH USING INDEX` | 前者逐行检查；后者可借助索引定位候选行 |
| 普通索引 vs唯一性 | 普通 `CREATE INDEX` 不禁止重复；`UNIQUE` 约束或唯一索引才表达唯一规则 |
| 单列索引 vs复合索引 | 后者的列顺序必须匹配常用谓词和输出需求 |
| 覆盖索引 vs更宽索引 | 覆盖减少回表，但空间和维护成本更高 |
| 外键 vs外键索引 | 声明外键不自动保证 SQLite 建普通索引 |
| 部分索引 vs通用索引 | 查询条件必须证明不会遗漏被索引子集外的行 |
| `DELETE` vs `VACUUM` | 删除释放为库内闲置页；`VACUUM` 压实文件 |
| 事务 vs多行 `INSERT` | 前者包裹多个语句；后者只是单语句原子性 |
| 锁错误 vs空结果 | 锁错误说明操作被阻塞，不表示业务无数据 |
| rollback journal vs WAL | 并发和锁现象不同，不能混用结论 |

### 4. 两个完整决策样例

#### 样例 1：优化“按人物找电影”的路径

- 读题：先由姓名找 `person_id`，再在 `stars` 中找 `movie_id`，最后查 `movies`。
- 推理：`people.name` 与 `stars.person_id` 是高频定位条件；若 `stars` 索引还包含 `movie_id`，索引就能直接提供中间列，减少回表。
- 结论：考虑 `people(name)` 与 `stars(person_id, movie_id)`，并用 `EXPLAIN QUERY PLAN` 验证。

#### 样例 2：一笔转账修改两个账户

- 读题：加款和扣款必须同成败；余额约束可能让第二条语句失败。
- 推理：这不是两个独立业务更新；失败后不能保留第一条变更，所以事务结束前要明确提交或回滚。
- 结论：用事务包裹两个 `UPDATE`，成功时 `COMMIT`，失败时显式 `ROLLBACK`。

## 来源

- [CS50 SQL · Week 5 官方视频](https://cs50.harvard.edu/sql/weeks/5/)
- [CS50 SQL · Week 5 官方笔记](https://cs50.harvard.edu/sql/notes/5/)
- [本地课堂源码](../lecture-source/README.md)
- [图片来源说明](images/README.md)
- [SQLite · EXPLAIN QUERY PLAN](https://www.sqlite.org/eqp.html)
- [SQLite · Query Planner](https://www.sqlite.org/queryplanner.html)
- [SQLite · Partial Indexes](https://www.sqlite.org/partialindex.html)
- [SQLite · Transaction](https://www.sqlite.org/lang_transaction.html)
- [SQLite · VACUUM](https://www.sqlite.org/lang_vacuum.html)

课程材料来自 CS50 / Harvard University，按[课程许可](https://cs50.harvard.edu/sql/license/)采用 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文是中文复习讲义，不是官方笔记的 1:1 翻译。
