# 会员签到表升级

AI 拟题 · Week 2 · 8 题。已有数据库保存了会员访问记录。现在要调整命名并记录来源，**保留原有数据**。本套起点结构由 AI 提供，待练习的是 ALTER，不用重新写建表答案。

## 第 1 题：检查旧库

在新的空库中依次执行 `starter.sql`、`seed.sql`。应有 `members`、`visits` 两张表，各 3 行。用 `.schema` 观察，在 `design.md` 说明：一名会员是否只能有一次访问？哪一列把访问记录关联到会员？

## 第 2 题：保留数据地改表

在 `migration.sql` 中完成以下结构变化，按列出的顺序执行：

1. 把 `visits` 重命名为 `checkins`。
2. 把 `note` 重命名为 `memo`，原有文本与 NULL 保持不变。
3. 增加 `source`：TEXT，非空，只允许 `'manual'` 或 `'import'`，省略时默认 `'manual'`；已有 3 行也应读取为 `'manual'`。
4. 删除不再使用的 `legacy_code` 列。

保留 `id`、`member_id`、主键和外键；不删除重建表，不清空数据，不改 `starter.sql` 代替迁移。`members` 不修改。需要 SQLite 3.35.0 或更高版本支持 DROP COLUMN；先用 `SELECT sqlite_version();` 查看。

## 第 3 题：检查升级结果

执行迁移一次，再运行提供的 `inspect.sql`：

- 外键开关应为 1；`checkins` 依次有 `id`、`member_id`、`memo`、`source` 四列。
- 外键仍关联到 `members.id`；`PRAGMA foreign_key_check;` 应没有结果行。
- `visits` 不再存在，`members` 仍有 3 行，`checkins` 有 3 行；记录编号、会员编号与原备注保持一致。

在 `answers.md` 记录实际结果。提供的 PRAGMA 仅用于观察，不需要把它们改写成自己的作答。

## 第 4 题：升级后的边界

逐个运行探针；每个探针都会回滚，之后仍应有 3 条签到。

| 文件 | 预期 |
|---|---|
| `01-omitted-source.sql` | 成功：新记录省略来源，使用默认值 |
| `02-null-source.sql` | 拒绝：显式 NULL |
| `03-unknown-member.sql` | 拒绝：不存在的会员 |
| `04-unknown-source.sql` | 拒绝：不在约定的来源集合中 |
| `05-repeat-member.sql` | 成功：同一会员允许多次签到 |

## 第 5 题：检查旧记录来源

在 `1.sql` 中查询来源为 `'manual'` 的签到。一行代表一次签到，依次输出 `id`、`member_id`、`source`，按 `id` 升序；应为 3 行、3 列。

## 第 6 题：包括零次签到的会员

在 `2.sql` 中统计每名会员的签到次数。依次输出会员 `id`、`name` 和 `checkin_count`；没有签到也要保留并显示 0。按 `checkin_count` 降序，同次数按会员 `id` 升序；应为 3 行、3 列。同名会员按编号分别统计。

## 第 7 题：找到没有备注的签到

在 `3.sql` 中查询 `memo` 为 NULL 的签到。依次输出签到 `id`、`member_id`，按签到 `id` 升序；应为 1 行、2 列。不是查空字符串。

## 第 8 题：改文件是否改变旧库

在 `answers.md` 简短回答：只修改原建表文件而不执行 SQL，已有库会变化吗？为什么本套不能像课堂 schema 文件那样先 DROP 再重建？同一迁移能否直接重复执行，原因是什么？

## 本地运行与自测

在项目根目录运行：

```sh
cd sql-exercise/cs50-sql/week-2/practice/06-schema-evolution
sqlite3 practice.db
```

```text
.headers on
.mode column
PRAGMA foreign_keys = ON;
.read starter.sql
.read seed.sql
.schema
```

完成第 2 题后，再在同一个连接运行：

```text
.read migration.sql
.read inspect.sql
.read 1.sql
.read probes/01-omitted-source.sql
```

重做时换一个新的数据库文件，避免重复创建表、重复导入与重复迁移。每次新连接都开启外键。探针一次只读一个，预期约束错误不等于练习失败。只运行空白作答文件没有报错，不代表迁移或查询已完成。

来源：原创中文需求，参考 [Week 2 官方笔记](https://cs50.harvard.edu/sql/notes/2/)、[SQLite ALTER TABLE](https://www.sqlite.org/lang_altertable.html)与[外键文档](https://www.sqlite.org/foreignkeys.html)。[返回题组入口](../README.md)。
