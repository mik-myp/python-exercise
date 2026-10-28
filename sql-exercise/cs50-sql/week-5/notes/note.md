# Week 5 · 优化：索引、事务与并发

## 本周问题与成果

前几周先保证查询和写入正确；本周开始观察它们怎样执行。课堂先用电影库研究索引和访问路径，再用银行库研究事务与并发。

本周复习目标：

1. 用 `EXPLAIN QUERY PLAN` 判断查询是扫描表还是使用索引。
2. 理解单列索引、复合索引、覆盖索引和部分索引各自服务的访问路径。
3. 说明索引的空间与维护代价，以及 `VACUUM` 回收的是什么空间。
4. 用事务把相关写入组成工作单元，并区分提交、回滚、锁等待和竞态。

索引优化访问路径，事务把相关写入作为一个工作单元；两者都不替代业务条件。

## 数据与源码地图

全项目主题追溯见[官方覆盖矩阵](../../官方覆盖矩阵.md)，源码运行方式见[源码执行地图](../../源码执行地图.md)。本周源码细节见[课堂源码说明](../lecture-source/README.md)。

| 实验线 | 源码 | 数据 | 观察 |
|---|---|---|---|
| 单列索引 | [indexes/where.sql](../lecture-source/indexes/where.sql) | `movies.db` 副本 | `SCAN` 与 `SEARCH USING INDEX` |
| 多表与覆盖索引 | [indexes/nested.sql](../lecture-source/indexes/nested.sql) | `movies.db` 副本 | 每个访问步骤的索引 |
| 部分索引 | [indexes/partial.sql](../lecture-source/indexes/partial.sql) | `movies.db` 副本 | 只含 2023 年记录的逻辑子集 |
| 空间回收 | [indexes/vacuum.sql](../lecture-source/indexes/vacuum.sql) | `movies.db` 副本 | 删除索引、重建、压实文件 |
| 事务与回滚 | [concurrency/transactions.sql](../lecture-source/concurrency/transactions.sql) | `bank.db` 副本 | 提交、`CHECK` 失败、`ROLLBACK` |
| 多连接竞态 | [concurrency/race_conditions.sql](../lecture-source/concurrency/race_conditions.sql) | 同一副本两个连接 | 检查与写入拆散后的交错风险 |

源码中 `nested.sql` 第二次创建同名 `person_index` 前缺少 `DROP INDEX`；`vacuum.sql` 写的 `people_index` 与实际 `person_index` 名称不一致。重演时应先核对对象名和当前 schema。

## 课堂检查点

| 检查点 | 必须观察到什么 |
|---|---|
| 无索引查找 | 按 `title` 查询需要扫描 `movies` |
| 建单列索引 | 执行计划从 `SCAN` 变为 `SEARCH` |
| 多表查询 | `people`、`stars`、`movies` 各步骤如何访问 |
| 覆盖索引 | 查询所需列都在索引中，减少回表 |
| 索引代价 | 空间增加，写入需要维护结构 |
| 部分索引 | 只服务能让 SQLite 确认不遗漏记录的谓词 |
| `VACUUM` | 删除对象后文件大小不会自动缩小 |
| 事务 | `BEGIN` / `COMMIT` / `ROLLBACK` 定义工作单元 |
| 多连接 | 写锁、等待或 `database is locked` 不是空结果 |

## 核心概念

### 数据模型与观察方法

`movies` 一行一部电影，`people` 一行一个人，`stars` 一行一个“人物出演电影”的关系。同名不代表同一个对象；查询路径沿 `id` 建立身份。

<a href="images/imdb-relationships.jpg"><img src="images/imdb-relationships.jpg" alt="人物与电影为多对多关系，电影可有关联评分" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

从笔记目录复制临时库：

```sh
work_dir=$(mktemp -d /tmp/cs50-week5.XXXXXX)
cp ../lecture-source/indexes/movies.db "$work_dir/movies.db"
sqlite3 "$work_dir/movies.db"
```

```sql
EXPLAIN QUERY PLAN
SELECT * FROM "movies"
WHERE "title" = 'Cars';
```

`EXPLAIN QUERY PLAN` 输出预计访问策略，不输出业务查询结果。CLI 中 `.timer on` 可观察耗时，但一次计时受缓存、数据和环境影响，不能当作稳定性能承诺。

### 单列索引

```sql
CREATE INDEX "title_index"
ON "movies" ("title");
```

创建后，相同条件可能从扫描整表变为按 `title_index` 搜索。索引不保证标题唯一，不改变符合条件的记录集合，也不保证没有 `ORDER BY` 时的输出顺序。

<a href="images/title-index-row-locations.jpg"><img src="images/title-index-row-locations.jpg" alt="按电影标题排序的索引条目通过编号指回原始记录" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：左侧是按标题排序的索引条目和定位信息，右侧是原记录；编号是课堂示意，不是课堂库的真实电影 ID。

删除索引后，执行计划会回到当前 schema 可用的访问方式：

```sql
DROP INDEX "title_index";
```

### 多表查询、复合索引与覆盖索引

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

可分别给常用条件建索引：

```sql
CREATE INDEX "person_index" ON "stars" ("person_id");
CREATE INDEX "name_index" ON "people" ("name");
```

若索引已经包含查询所需列，可减少回表：

```sql
DROP INDEX "person_index";
CREATE INDEX "person_index" ON "stars" ("person_id", "movie_id");
```

- `(person_id, movie_id)` 适合“从人物找电影”。
- 不能默认反过来 `(movie_id, person_id)` 对“从电影找人物”同样高效。
- 复合索引的列顺序服务于查询谓词和所需列。
- 外键声明本身不会让 SQLite 自动创建普通索引。

### 索引代价

索引通常使用 B-tree 组织。导航节点把查找引向相应区段，避免从第一行逐条扫描：

<a href="images/btree-title-sections.jpg"><img src="images/btree-title-sections.jpg" alt="索引导航节点按标题范围指向不同分区" width="640" height="360" style="max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

代价包括：

- 索引占用额外空间。
- `INSERT`、`UPDATE`、`DELETE` 涉及索引列时要维护结构。
- 覆盖索引更宽，空间和维护成本也可能更高。
- 每列都建索引通常会让写入和多用途查询同时变差。

优化应从一个具体查询、当前数据和执行计划开始，而不是泛泛执行“加索引更快”。

### 部分索引与 `VACUUM`

部分索引只保存满足条件的行：

```sql
CREATE INDEX "recents"
ON "movies" ("title")
WHERE "year" = 2023;
```

它可服务 `year = 2023` 且输出列能由索引和行定位满足的查询；不能因为存在该索引，就假定 `year = 1998` 也能使用。查询条件必须让 SQLite 确认不会遗漏记录。

删除索引或数据后，闲置页可能留在库文件中供后续复用，文件大小不一定立即缩小：

```sql
DROP INDEX "person_index";
VACUUM;
```

`VACUUM` 重建并压实文件，适合回收较多闲置空间。它不是每次 `DELETE` 的必需步骤，也不等同于安全擦除或备份压缩。运行前应结束事务并预留临时空间。

### 事务与 ACID

`bank.db` 的 `accounts` 表带非负余额约束。一次转账包含加款和扣款两部分，应作为一个工作单元：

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

ACID 在这里的含义：

| 属性 | 关注点 |
|---|---|
| Atomicity | 这笔业务要么整体提交，要么回滚 |
| Consistency | 约束和业务规则不被破坏 |
| Isolation | 其他连接不直接看到半成品事务 |
| Durability | 成功提交后的结果可按持久化配置重新读取 |

未 `COMMIT` 时，本连接可能已经看到自己的变更；独立连接通常不能读取未提交数据。提交才把整笔变更确认下来。

### 报错后必须处理事务

继续转账可能触发 `CHECK`：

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

SQLite 默认 `ABORT` 冲突处理通常只回滚当前失败语句，同一事务中先前已成功语句的变更可能仍留在事务内。因此不能捕获报错后不作处理就继续提交，否则可能只保留加款。显式 `ROLLBACK` 恢复到事务开始前状态。

### 多连接、锁与竞态

**并发**是多个连接交错处理操作；**竞态**是业务根据共享数据作决定，结果却取决于交错顺序。两个人同时读取同一余额，再各自基于旧值扣款，可能造成超扣或总额不一致。

把业务检查和后续写入放入适当事务，并处理锁冲突。SQLite 同一库可有多个读者，但同时只允许一个写者。

在连接 A 中：

```sql
BEGIN EXCLUSIVE TRANSACTION;
```

在连接 B 对同一副本查询时，B 可能等待锁，或等待到期后报 `database is locked`。回到 A：

```sql
ROLLBACK;
```

释放后 B 可重新执行。锁错误表示当前操作不能继续，不是查询结果为空。事务应尽量短；重试应基于完整业务操作，不能只跳过失败语句继续。

本节限定 rollback journal 模式和普通独立连接。WAL 允许读者与写者在更多情况下并行，`EXCLUSIVE` 的现象不能直接推广。

## 预期错误与运行提醒

- 索引、删除索引和 `VACUUM` 都修改临时副本，不要直接改课堂库。
- 每次实验从新的 `movies.db` / `bank.db` 副本开始，避免旧索引或旧事务干扰计划。
- `nested.sql` 需要先补上缺失的 `DROP INDEX`，否则重建同名索引会报错。
- `vacuum.sql` 中的 `people_index` 与实际 `person_index` 名称不同。
- 事务中的 `CHECK` 错误是预期现象；报错后要显式提交或回滚，不能悬空。
- 多连接实验必须两个客户端指向同一副本并按注释交错，不能顺序整跑。
- rollback journal 与 WAL 的锁行为不同，不能混为一谈。

## 跨周连接

- Week 1 的多表查询是本周索引与执行计划的主要对象。
- Week 3 的写入操作在事务中获得业务边界。
- Week 6 的服务器数据库会提供更强的账号、权限和并发管理，但事务思维仍要保留。

## 复习自测

### 闭卷问题

1. 为什么优化前先确认查询语义正确？
2. `EXPLAIN QUERY PLAN` 输出业务结果还是访问策略？
3. `SCAN movies` 和 `SEARCH ... USING INDEX` 表示什么差别？
4. `USING COVERING INDEX` 为什么可以少一次回表？
5. `(person_id, movie_id)` 为什么适合“从人物找电影”？反过来为什么不能默认同样高效？
6. 为什么外键列不会只因声明外键就自动获得普通索引？
7. 为什么不能给每列都建索引？
8. 部分索引 `WHERE year = 2023` 为什么不能服务 `year = 1998`？
9. `VACUUM` 回收什么空间？为什么不是每次 `DELETE` 后的必需步骤？
10. 事务中第二条 `UPDATE` 因 `CHECK` 失败后，第一条成功语句是否自动消失？
11. 什么情况下必须显式 `ROLLBACK`？
12. rollback journal 中 `BEGIN EXCLUSIVE` 对独立读者的影响，为什么不能直接推广到 WAL？

### 运行观察题

1. 复制 `movies.db`，分别查看 `title = 'Cars'` 在无索引、建索引、删索引后的执行计划。
2. 复制 `bank.db`，执行一次完整转账并 `COMMIT`；再执行会触发 `CHECK` 的事务并 `ROLLBACK`，记录前后余额。
3. 用两个连接指向同一银行副本，在 A 开启 `BEGIN EXCLUSIVE`，尝试 B 查询，观察等待或锁错误，再回滚 A。

## 官方资料与许可

原作与插图：CS50 / Harvard University。本地中文整理、示例校准及图文取舍遵循[课程许可](https://cs50.harvard.edu/sql/license/)与 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文保留索引与并发实验路径，压缩课堂计时叙事和低复习价值问答，不作为官方笔记的 1:1 翻译。

- 本地资料：[课堂源码](../lecture-source/README.md)、[图片来源说明](images/README.md)。
- 项目索引：[官方覆盖矩阵](../../官方覆盖矩阵.md)、[源码执行地图](../../源码执行地图.md)。

参考文档：

- [CS50 SQL Week 5 视频及资源](https://cs50.harvard.edu/sql/weeks/5/)
- [CS50 SQL Week 5 官方笔记](https://cs50.harvard.edu/sql/notes/5/)
- [SQLite：查询计划](https://www.sqlite.org/eqp.html)
- [SQLite：查询规划与索引](https://www.sqlite.org/queryplanner.html)
- [SQLite：部分索引](https://www.sqlite.org/partialindex.html)
- [SQLite：事务](https://www.sqlite.org/lang_transaction.html)
- [SQLite：默认约束冲突处理](https://www.sqlite.org/lang_conflict.html)
- [SQLite：连接间隔离](https://www.sqlite.org/isolation.html)
- [SQLite：VACUUM](https://www.sqlite.org/lang_vacuum.html)
