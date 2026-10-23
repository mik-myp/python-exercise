# Week 5 课堂源码

从[本周视频页](https://cs50.harvard.edu/sql/weeks/5/)实际提供的 [src5.zip](https://cdn.cs50.net/sql/2023/x/lectures/5/src5.zip) 获取。归档内的两个索引目录均保留，未把重复版本擅自合并：共 10 个 SQL 文件、3 个数据库文件和一份 [官方原始文件列表](official-README.md)。86 行代码注释已译为中文；除注释外的字节、SQL 和字面量与下载内容一致。

## 文件与前提

| 目录 | 文件 | 用途 |
|---|---|---|
| `indexes/` | `movies.db`、`where.sql`、`nested.sql`、`partial.sql`、`vacuum.sql` | 单列、多列、覆盖、部分索引及空间回收 |
| `index/` | 同名的 5 个文件 | 官方归档附带的另一版；SQL 与 `indexes/` 基本相同，注释有差异 |
| `concurrency/` | `bank.db`、`transactions.sql`、`race_conditions.sql` | 事务、失败回滚及多连接竞态 |

两个 `movies.db` 均为 104,689,664 字节，原始 SHA-256 相同。`bank.db` 为 8,192 字节。索引示例含 SQLite 命令行专用的 `.schema`、`.timer`，请使用本地 `sqlite3`，不能直接整份交给 Python `execute`。

本地核验限制：电影原库的 `PRAGMA integrity_check` 为 `ok`，但 `PRAGMA foreign_key_check` 检出 1 条 `stars` 指向 `people` 的缺失引用，两份同哈希原件均如此。保留官方数据不修补；本周使用的 `Cars`、`Tom Hanks`、部分索引及事务示例均已独立验证。不能把文件结构完整等同于全部外键合法。

数据库原件作为可恢复输入保留。**索引、转账、回滚和 VACUUM 只在副本执行。** 从本目录准备临时副本：

```sh
work_dir=$(mktemp -d /tmp/cs50-week5.XXXXXX)
cp indexes/movies.db "$work_dir/movies.db"
cp concurrency/bank.db "$work_dir/bank.db"
sqlite3 "$work_dir/movies.db"
```

在交互终端按讲解分段输入，或对不含预期错误的脚本使用 `.read`。每次重新实验，从原件再复制一份；重置副本不改 SQL 作答文件。银行初始余额为 Alice 10、Bob 20、Charlie 30，`balance` 有非负 CHECK 约束。

## 逐份使用提醒

- `where.sql`：在新副本执行。创建并删除 `title_index`；重复执行前确认没有同名残留。输出时间受缓存、机器与数据规模影响，不保证课堂倍数。
- `nested.sql`：官方两版都在已有 `person_index` 后再次以同名创建覆盖索引，直接整份运行会报 `index person_index already exists`。这是归档步骤遗漏，并非新增索引语法不合法。在第二次创建之前，交互执行 `DROP INDEX "person_index";`，再继续。原源码 SQL 保留不动，正文采用完整步骤。
- `partial.sql`：使用真实列 `title`，索引只含 `year = 2023` 的记录。2023 是课堂固定年份，不是系统当前年份。官方笔记网页出现的 `titles` 不能当作本库列名。
- `vacuum.sql`：会删除指定索引并重建文件，不能在打开的事务中执行。源码写的是 `people_index`，而 `nested.sql` 创建的是 `person_index`；因此前者不会删除后者，不能据此声称“已移除全部索引”。需要时按真实名字另行删除。不要把 VACUUM 当作对备份、磁盘或所有介质的不可恢复承诺。
- `transactions.sql`：按段观察；有两次**刻意触发的 CHECK 错误**。默认行为中止当前语句，之前的成功语句可能仍保留，事务内须继续执行给定的 `ROLLBACK`。不要把该脚本当成可用 `-bail` 一次跑完的迁移。不要忽略报错后直接 COMMIT。
- `race_conditions.sql`：标记了连接 1、2、3 的交错顺序，必须打开多个终端指向同一副本逐段操作。它展示把业务步骤拆成独立提交的危险情形，不是安全转账实现；整份顺序执行不能证明并发行为。

未提交的 UPDATE 已经执行，本连接能够读到；其他独立连接通常只读到已提交值。笔记的锁演示限定默认 rollback journal；WAL 下 `EXCLUSIVE` 不会以相同方式阻止其他读者。不要由课堂的简图推导所有数据库都会将全部事务逐个执行。

官方原始 README 中的 `index/bank.db`、`concurrency/locks.sql` 并非归档真实路径；真实文件分别是 `concurrency/bank.db`、`concurrency/race_conditions.sql`。这里不补造不存在的官方文件。

## 来源与校验

[sources.json](sources.json) 记录视频页哈希、下载 URL、ZIP 哈希、每个归档成员的原始哈希和本地哈希。可用 `shasum -a 256` 对照检查；注释翻译后的 SQL 应匹配 `local_sha256`，数据库应同时匹配两个哈希。

来源：CS50 / Harvard University，[课程许可](https://cs50.harvard.edu/sql/license/)，[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。本地仅作中文注释与使用说明改编。2026-10-23 获取。
