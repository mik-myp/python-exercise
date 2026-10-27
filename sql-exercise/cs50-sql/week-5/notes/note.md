# Week 5 · 优化：索引、事务与并发

前几周先保证查询和写入正确；本周开始观察它们怎样执行。课堂先用电影库研究索引和访问路径，再用银行库研究事务与并发。

查询先要答对“每行代表什么”，再考虑怎样少读数据。索引优化访问路径，事务把相关写入作为一个工作单元；两者都不替代业务条件。

## 课堂演示路线

官方课堂分两条实验线：先用电影库观察“没有索引 → 建索引 → 读执行计划 → 权衡空间和维护成本”，再用银行库观察事务、失败回滚和多连接竞态。两条线都只应修改临时副本：

| 课堂阶段 | 源码 | 使用数据库 | 观察重点 |
|---|---|---|---|
| 单列索引 | [where.sql](../lecture-source/indexes/where.sql) | `movies.db` 副本 | `SCAN` 与 `SEARCH USING INDEX` |
| 多表与覆盖索引 | [nested.sql](../lecture-source/indexes/nested.sql) | `movies.db` 副本 | 给姓名、出演关系分别匹配访问路径 |
| 部分索引 | [partial.sql](../lecture-source/indexes/partial.sql) | `movies.db` 副本 | 只保存 `year = 2023` 的逻辑子集 |
| 空间回收 | [vacuum.sql](../lecture-source/indexes/vacuum.sql) | `movies.db` 副本 | 删除索引后重建、压实库文件 |
| 事务与回滚 | [transactions.sql](../lecture-source/concurrency/transactions.sql) | `bank.db` 副本 | 成功提交、CHECK 失败后的语句级回滚 |
| 多连接竞态 | [race_conditions.sql](../lecture-source/concurrency/race_conditions.sql) | 同一个 `bank.db` 副本的多个连接 | 拆散检查和写入会依赖交错顺序 |

`nested.sql` 第二次创建同名 `person_index` 前缺 `DROP INDEX`，完整重演时先删除旧索引；`vacuum.sql` 写的 `people_index` 与实际 `person_index` 不同名，不能证明已删除全部索引。`race_conditions.sql` 必须按注释在多个终端交错执行，不能顺序整跑。目录中 `index/` 与 `indexes/` 是官方归档的两套相近版本，下文使用 `indexes/`。

### 源码阅读约定

索引线每次从新的 `movies.db` 副本开始：先看无索引计划，再建索引、看计划、比较复合索引和部分索引，最后才考虑删除索引与 `VACUUM`。并发线从新的 `bank.db` 副本开始；`transactions.sql` 要在终端逐段运行并处理预期 `CHECK` 错误，`race_conditions.sql` 必须打开多个连接指向同一个副本按注释交错。不要把课堂计时当作稳定性能承诺，判断访问路径以 `EXPLAIN QUERY PLAN` 和当前版本为准。

## 从一次电影查找开始

源码：[where.sql](../lecture-source/indexes/where.sql)，使用课堂 [movies.db](../lecture-source/indexes/movies.db) 的临时副本。

课堂先按标题查找 `Cars`，发现没有可用索引时需要扫描整张电影表。这个起点说明：优化要从一个具体查询和它的执行计划开始，而不是泛泛地说“加索引更快”。

`movies` 一行一部电影，`people` 一行一个人，`stars` 一行一个人物与电影的出演关系。同名不代表同一个对象。

| 表 | 字段 | 含义 |
|---|---|---|
| `movies` | `id` | 电影身份，整数主键 |
| `movies` | `title` | 标题 |
| `movies` | `year` | 年份，可以为 NULL |
| `people` | `id` | 人物身份，整数主键 |
| `people` | `name` | 姓名 |
| `people` | `birth` | 出生年份，可以为 NULL |
| `stars` | `movie_id` | 电影编号，复合主键的第一列 |
| `stars` | `person_id` | 人物编号，复合主键的第二列 |

`ratings` 是本库的评分表，本周示例不需要它。

图中的 Person、Movie 是概念名称，对应真实表 `people`、`movies`。出演关系落在 `stars`。

<a href="images/imdb-relationships.jpg"><img src="images/imdb-relationships.jpg" alt="人物与电影为多对多关系，电影可有关联评分" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：先沿人物身份找出演关系，再沿电影身份取标题；不是按姓名直接连接电影。

从本笔记目录打开临时副本，索引和写入不会更改课堂原件：

```sh
work_dir=$(mktemp -d /tmp/cs50-week5.XXXXXX)
cp ../lecture-source/indexes/movies.db "$work_dir/movies.db"
sqlite3 "$work_dir/movies.db"
```

查标题为 `Cars` 的电影，要输出电影明细，不需要聚合：

```sql
SELECT * FROM "movies"
WHERE "title" = 'Cars';

EXPLAIN QUERY PLAN
SELECT * FROM "movies"
WHERE "title" = 'Cars';
```

**`EXPLAIN QUERY PLAN` 展示预计访问策略，不返回业务查询结果。**

新副本中此查询需要扫描 `movies`。

命令行中输入 `.timer on` 可观察真实耗时，重点看 `real`。一次计时会受缓存影响，不作为固定性能承诺。

## 建索引，然后读计划

继续使用 [where.sql](../lecture-source/indexes/where.sql)。

看到 `SCAN movies` 后，课堂为常用的 `title` 条件建立索引，再用 `EXPLAIN QUERY PLAN` 确认计划是否改变。**索引**是额外保存、帮助定位记录的结构。查询经常按标题筛选，才考虑给标题建立索引：

```sql
CREATE INDEX "title_index" ON "movies" ("title");

EXPLAIN QUERY PLAN
SELECT * FROM "movies"
WHERE "title" = 'Cars';
```

索引创建后也保存在数据库 schema 中，重连后仍可使用，直到删除索引。此时计划会以 `title_index` 搜索标题，再取得对应电影行。索引不保证标题唯一，不改变符合条件的记录集合，也不保证没有 `ORDER BY` 的输出顺序。

| 查询步骤 | 未建对应索引 | 建立索引后 |
|---|---|---|
| 按 `title` 找电影 | `SCAN movies` | `SEARCH movies USING INDEX title_index` |
| 按 `name` 找人物 | `SCAN people` | `SEARCH people USING COVERING INDEX name_index` |
| 按 `person_id` 找出演关系 | `SCAN stars` | 单列索引为 `SEARCH stars USING INDEX person_index`；`(person_id, movie_id)` 为 `SEARCH stars USING COVERING INDEX person_index` |

计划文本随 SQLite 版本和完整查询形状可能不同；复习时先看表、索引、条件与是否回表，不把上述文本当成固定输出模板。

| 计划中的信息 | 读法 |
|---|---|
| `SCAN movies` | 扫描表 |
| `SEARCH ... USING INDEX` | 借索引定位符合条件的范围 |
| `USING COVERING INDEX` | 该步骤所需列均可从索引取得，无需再回表取列 |
| `USING INTEGER PRIMARY KEY` | 按整数主键直接定位记录 |
| `SCAN ... USING ... INDEX` | 扫描索引；仍使用了索引，不能只看 SCAN 一词 |
| `USE TEMP B-TREE` | 另用临时结构处理分组、排序或去重等 |

计划文本随版本变化，重点看表、索引与条件。

SQLite 的整数主键通常直接对应行定位，不必再为本例的 `movies.id` 另建相同索引。

外键列则**不会仅因声明外键就自动获得普通索引**。

移除这个索引，再观察相同查询的计划，会回到原来的访问方式：

```sql
DROP INDEX "title_index";
```

## 多表查询：分别减少各步读取

源码：[nested.sql](../lecture-source/indexes/nested.sql)。

单列索引只解决一个步骤。课堂接着查 Tom Hanks 参演的电影，把计划拆成“按姓名找人、按人找出演关系、按电影编号取标题”，再分别观察哪个步骤仍在扫描。

要找 `Tom Hanks` 参演的电影，每行应是一部电影的标题。内层先提供人物身份，再提供电影编号，外层取这些电影的标题：

```sql
SELECT "title" FROM "movies"
WHERE "id" IN (
    SELECT "movie_id" FROM "stars"
    WHERE "person_id" = (
        SELECT "id" FROM "people"
        WHERE "name" = 'Tom Hanks'
    )
);
```

本库该姓名只有一个人物，标量子查询成立。遇到多人同名时，先明确身份或改用适合多值的条件。

用 `IN` 表示电影成员筛选，不会因多条匹配的出演关系复制同一电影行。

两个不同电影仍可能标题相同，不应为标题相同就删掉一行。

计划里外层按电影主键定位；主要缺口在姓名查找和按人物找出演记录。分别建立索引：

```sql
CREATE INDEX "name_index" ON "people" ("name");
CREATE INDEX "person_index" ON "stars" ("person_id");
```

`people.name` 的索引也保存对应行的定位信息，本例的 `id` 是整数主键，因此这一步可以是覆盖访问。`stars` 单列索引只负责找 `person_id`，还需要从表取得 `movie_id`。

**复合索引**按多个键组成顺序；把人物查找用的列放在前面，并带上返回的电影编号，可覆盖这一小步：

```sql
DROP INDEX "person_index";
CREATE INDEX "person_index" ON "stars" ("person_id", "movie_id");

EXPLAIN QUERY PLAN
SELECT "movie_id" FROM "stars"
WHERE "person_id" = (
    SELECT "id" FROM "people"
    WHERE "name" = 'Tom Hanks'
);
```

该计划中姓名查找和出演关系查找都可使用覆盖索引。

再看完整电影查询，优化的是各个访问步骤，成员筛选语义没有变化。

`(person_id, movie_id)` 适合从人物找电影。不能不看计划，就假定反过来按电影找人物同样高效。

原文件缺少第二次创建同名索引前的 `DROP`，照整份执行会报重名错误。这里使用完整步骤。

## 为什么不为每列都建索引

这一节综合 [where.sql](../lecture-source/indexes/where.sql) 和 [nested.sql](../lecture-source/indexes/nested.sql) 的取舍。课堂看到索引能减少读取后，立即转向反面问题：索引本身也要占用空间，插入、删除或修改索引列时还要维护结构。

<a href="images/title-index-row-locations.jpg"><img src="images/title-index-row-locations.jpg" alt="按电影标题排序的索引条目通过编号指回原始记录" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：左侧是排序键与定位信息，右侧是原记录；这里的 1～9 是讲解用示意编号，不是课堂库真实电影 ID。

<a href="images/btree-title-sections.jpg"><img src="images/btree-title-sections.jpg" alt="索引导航节点按标题范围指向不同分区" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：导航节点把查找引向相应区段。SQLite 使用 B-tree 组织索引，不需要每次从第一条标题开始逐行找。

索引会占额外空间。插入、删除或修改索引列时，也要维护结构。

**从常用查询的筛选、关联和输出反推索引**，再比较计划，不能按字段数量盲目建满。

覆盖索引更宽，也意味着更多保存和维护成本。

## 部分索引与空间回收

源码：[partial.sql](../lecture-source/indexes/partial.sql)、[vacuum.sql](../lecture-source/indexes/vacuum.sql)。

如果查询总是只碰某个子集，就不必让索引保存全表记录。课堂用 `year = 2023` 引入部分索引；删除索引后，再讨论库文件空间为什么不会立刻缩小。

**部分索引**只保存满足条件的记录。

若业务主要查 2023 年电影，可以让较小的索引只覆盖这批记录。年份是课堂固定条件，不随今天改变。

```sql
CREATE INDEX "recents" ON "movies" ("title")
WHERE "year" = 2023;

EXPLAIN QUERY PLAN
SELECT "title" FROM "movies"
WHERE "year" = 2023;

EXPLAIN QUERY PLAN
SELECT "title" FROM "movies"
WHERE "year" = 1998;
```

第一条查询可扫描较小的 `recents`，虽显示 `SCAN` 也有价值。第二条不能靠只含 2023 年记录的索引取得 1998 年全部结果。

查询条件须让 SQLite 能确认不会遗漏记录。不能任意变换条件后，就期待采用该索引。

真实列为 `title`，并非官方网页该处误写的 `titles`。

删除索引后，其页可能留作库内复用，数据库文件未必立刻缩小。

`VACUUM` 重建并压实文件，适合回收较多闲置空间。应在事务结束后运行，并预留临时磁盘空间。

```sql
DROP INDEX "person_index";
VACUUM;
```

这只删除明确指定的索引，`name_index`、`recents` 仍存在。回收空间不是每次 DELETE 的必需步骤，也不等于对备份或存储介质作不可恢复保证。

`vacuum.sql` 中的 `people_index` 与实际 `person_index` 不同名，索引名差异见[源码使用提醒](../lecture-source/README.md)。

## 事务：把一次转账作为整体

源码：[transactions.sql](../lecture-source/concurrency/transactions.sql)。另开临时银行副本。

索引线解决“读得少”，银行线解决“写得对”。一笔转账包含 Bob 加款和 Alice 扣款；若拆成独立语句，中途可能出现总额不一致。课堂因此把两条 `UPDATE` 放进同一个事务。

`accounts` 一行一个账户，按 `id` 区分，`balance` 是非负整数。课堂金额按同一单位计算。

| 字段 | 含义 |
|---|---|
| `id` | 账户身份，整数主键 |
| `name` | 账户姓名 |
| `balance` | 余额，有 `CHECK(balance >= 0)` |

```sh
cp ../lecture-source/concurrency/bank.db "$work_dir/bank.db"
sqlite3 "$work_dir/bank.db"
```

<a href="images/bank-transfer-balances.jpg"><img src="images/bank-transfer-balances.jpg" alt="Alice 初始余额 10，Bob 初始余额 20，Charlie 余额 30；Alice 向 Bob 转账 10" width="640" height="360" style="display:block;width:640px;max-width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;"></a>

图：Bob 加 10 与 Alice 减 10 必须组成一次工作，总额应保持不变。

**事务**把相关语句作为同一个提交或撤销单元。`BEGIN TRANSACTION` 开始，`COMMIT` 提交，`ROLLBACK` 撤销尚未提交的变化。

```sql
SELECT "id", "name", "balance" FROM "accounts"
ORDER BY "id";

BEGIN TRANSACTION;
UPDATE "accounts" SET "balance" = "balance" + 10 WHERE "id" = 2;
UPDATE "accounts" SET "balance" = "balance" - 10 WHERE "id" = 1;
COMMIT;
```

结果是 Alice 0、Bob 30、Charlie 30，总额仍为 60。

未 `COMMIT` 时，`UPDATE` **已经在本连接生效且可被本连接查询到**。通常其他独立连接不能读到未提交变化。

`COMMIT` 才把整笔变更确认为已提交。

| ACID | 在这里关心什么 |
|---|---|
| 原子性 Atomicity | 一起提交或一起回滚，不能只完成半笔转账 |
| 一致性 Consistency | 满足约束；“借贷总额相等”等业务规则仍需程序正确实现 |
| 隔离性 Isolation | 并发连接不会直接读到这笔转账未提交的半成品 |
| 持久性 Durability | 成功提交的结果在正常持久化配置下可在重新打开库后读取 |

### 报错不等于整笔已撤销

继续按 [transactions.sql](../lecture-source/concurrency/transactions.sql) 分段执行。第一笔转账成功后，Alice 已经没有余额；课堂接着再转 10，并在交互终端逐条运行，遇到预期错误后继续执行 `ROLLBACK`：

```sql
BEGIN TRANSACTION;
UPDATE "accounts" SET "balance" = "balance" + 10 WHERE "id" = 2;
UPDATE "accounts" SET "balance" = "balance" - 10 WHERE "id" = 1; -- 预期 CHECK 错误
SELECT "id", "balance" FROM "accounts" ORDER BY "id";
ROLLBACK;
SELECT "id", "balance" FROM "accounts" ORDER BY "id";
```

默认 `CHECK` 失败通常只撤销失败的 `UPDATE`，第一次成功的加款仍留在事务内。官方笔记容易读成“前面语句也没有运行”；按 SQLite 官方文档，默认 `ABORT` 只回滚当前失败语句，同一事务中先前语句的变更保留。

回滚前本连接看见 Bob 40，`ROLLBACK` 后恢复 Bob 30。

**不能捕获报错后不作处理就提交**，否则可能只保留加款。

## 多连接：隔离与竞态

源码：[race_conditions.sql](../lecture-source/concurrency/race_conditions.sql)，需要多个连接指向同一个银行副本。

单个转账的事务边界确定后，课堂再把问题推进到多个用户同时读写。**并发**是多个连接交错处理操作。**竞态**是业务根据共享数据作决定，结果却取决于交错顺序。

例如两个人分别读到同一笔余额，再把“检查与扣款”拆散到独立提交，可能各自按旧值作决定。

需要把业务检查和后续写入放入适当的事务，再处理锁冲突。

SQLite 同一库可有多个读者，但同时只允许一个写者。

这不是“所有数据库的所有事务都只能依次处理”。本节沿用默认 rollback journal 回滚日志模式，且是普通独立连接。

在连接 A 开始独占事务，并暂不结束：

```sql
BEGIN EXCLUSIVE TRANSACTION;
```

在连接 B 对同一银行副本运行：

```sql
SELECT "id", "balance" FROM "accounts" ORDER BY "id";
```

B 会等待锁，或在等待到期时报 `database is locked`，不是返回空结果。回到 A 释放锁：

```sql
ROLLBACK;
```

此时 B 重新查询可以成功。事务要短，看到锁错误后先处理当前事务、再按完整业务操作重试，不能只跳过失败语句继续。

> 此处演示限定 rollback journal。WAL 是另一种日志模式，允许读者与写者在更多情况下并行；其中 EXCLUSIVE 不会以相同方式阻止其他读者，不应把本节现象推广到所有配置。

## 复习自测

1. 为什么优化前先要确认查询语义正确？
2. `EXPLAIN QUERY PLAN` 输出的是业务结果还是预计访问策略？
3. `SCAN movies` 和 `SEARCH ... USING INDEX` 表示什么差别？
4. `USING COVERING INDEX` 为什么可以少一次回表取列？
5. `(person_id, movie_id)` 为什么适合“从人物找电影”？反过来为什么不能默认同样高效？
6. 为什么外键列不会只因声明外键就自动获得普通索引？
7. 部分索引 `WHERE year = 2023` 为什么不能服务 `year = 1998`？
8. 为什么不能给每列都建索引？
9. `VACUUM` 回收什么空间？为什么不是每次 `DELETE` 后的必需步骤？
10. 事务中第二条 `UPDATE` 因 `CHECK` 失败后，第一条成功语句是否自动消失？
11. 什么情况下必须显式 `ROLLBACK`？
12. rollback journal 中 `BEGIN EXCLUSIVE` 对独立读者的影响，为什么不能直接推广到 WAL？
13. 索引创建后保存在哪里？删除前后应如何确认执行计划变化？

## 官方资料与许可

- [CS50 SQL Week 5 视频及资源](https://cs50.harvard.edu/sql/weeks/5/)
- [Week 5 完整官方笔记](https://cs50.harvard.edu/sql/notes/5/)
- [本地官方源码与运行提醒](../lecture-source/README.md)
- [SQLite：查询计划](https://www.sqlite.org/eqp.html)
- [SQLite：查询规划与索引](https://www.sqlite.org/queryplanner.html)
- [SQLite：部分索引](https://www.sqlite.org/partialindex.html)
- [SQLite：事务](https://www.sqlite.org/lang_transaction.html)
- [SQLite：默认约束冲突处理](https://www.sqlite.org/lang_conflict.html)
- [SQLite：连接间隔离](https://www.sqlite.org/isolation.html)
- [SQLite：VACUUM](https://www.sqlite.org/lang_vacuum.html)

原作与插图：CS50 / Harvard University。本地中文整理、示例校准及图文取舍遵循[课程许可](https://cs50.harvard.edu/sql/license/)与 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本文保留索引与并发实验路径，压缩课堂计时叙事和低复习价值问答，不作为官方笔记的 1:1 翻译；原图未改写像素，逐图取舍与哈希见 [images/README.md](images/README.md)。
