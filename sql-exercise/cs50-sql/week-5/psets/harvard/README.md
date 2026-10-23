# your.harvard：为选课查询设计索引

## 问题背景

Harvard 的 `my.harvard` 用于查询课程和选课。本题提供课程、学生与选课数据，希望你根据常见查询设计索引，提高响应速度；每列都建索引并非合理答案，需同时考虑磁盘空间和写入维护成本。

这是开放型设计题，没有唯一的索引数量、列组合或命名。查询是题目给定的工作负载，即数据库反复处理的一组需求；**需要作答的是索引设计，不是重写七道查询**。

## 练习文件

- [harvard.db](harvard.db)：真实官方库，25,817,088 字节。
- [indexes.sql](indexes.sql)：官方提供的零字节空白作答文件，写入最终保留的 `CREATE INDEX` 语句。
- [typical-queries.sql](typical-queries.sql)：从题面提取的 7 条官方典型查询；是题给代码，SQL 与字面量保持原样，没有附带索引答案。
- [官方题页](https://cs50.harvard.edu/sql/psets/5/your.harvard/) · [原始 distribution](https://cdn.cs50.net/sql/2024/x/psets/5/harvard.zip) · [下载哈希清单](../sources.json)。

## 数据库结构

学生与课程通过选课表形成多对多关系；课程与毕业要求通过 `satisfies` 关联。字段以下方实际数据库为准，不凭显示名称推断唯一性。

### `students`：学生

| 字段 | 含义 |
|---|---|
| `id` | 学生身份，整数主键 |
| `name` | 学生姓名，不据此合并同名学生 |

### `courses`：某学期开设的一门课

| 字段 | 含义 |
|---|---|
| `id` | 这条课程记录的身份，整数主键 |
| `department` | 院系，例如 `Computer Science`、`Economics`、`Philosophy` |
| `number` | 课程号，例如 `50`、`12`、`330` |
| `semester` | 学期，例如 `Spring 2024`、`Fall 2023` |
| `title` | 课程标题，例如 `Introduction to Computer Science` |

### `enrollments`：选课记录

| 字段 | 含义 |
|---|---|
| `id` | 选课记录身份，整数主键 |
| `student_id` | 学生编号，关联 `students.id` |
| `course_id` | 课程记录编号，关联 `courses.id` |

### `requirements`：毕业要求类别

| 字段 | 含义 |
|---|---|
| `id` | 要求身份，整数主键 |
| `name` | 要求名称 |

### `satisfies`：课程满足的要求

| 字段 | 含义 |
|---|---|
| `id` | 课程与要求组合的记录身份，整数主键 |
| `course_id` | 课程编号，关联 `courses.id` |
| `requirement_id` | 满足的要求编号，关联 `requirements.id` |

## 官方作答要求

在 `indexes.sql` 中写一组索引创建语句，加速下列典型查询。索引数量与列由你决定，只保留需要的索引，权衡读取速度、磁盘空间和 `INSERT`、`UPDATE`、`DELETE` 的成本。

下面 7 条 SQL **由官方题目给出，可以直接用于分析**。保持其功能、筛选和输出，观察 `EXPLAIN QUERY PLAN`，再设计索引，不在题给代码里藏入索引方案。

### 典型查询 1：学生历史选课

按学生 `id = 3` 查询全部选课课程，依次输出课程 `title`、`semester`，每行一条选课匹配。没有额外学期筛选或排序。

```sql
SELECT "courses"."title", "courses"."semester"
FROM "enrollments"
JOIN "courses" ON "enrollments"."course_id" = "courses"."id"
JOIN "students" ON "enrollments"."student_id" = "students"."id"
WHERE "students"."id" = 3;
```

### 典型查询 2：某门课的学生

找出 `Computer Science` 院系、课程号 `50`、`Fall 2023` 学期的选课学生，依次输出学生 `id`、`name`。按学生身份做成员筛选，不额外要求排序。

```sql
SELECT "id", "name"
FROM "students"
WHERE "id" IN (
    SELECT "student_id"
    FROM "enrollments"
    WHERE "course_id" = (
        SELECT "id"
        FROM "courses"
        WHERE "courses"."department" = 'Computer Science'
        AND "courses"."number" = 50
        AND "courses"."semester" = 'Fall 2023'
    )
);
```

### 典型查询 3：按选课人数排序

仅统计 `Fall 2023`，每行一门有选课记录的课程。输出课程 `id`、`department`、`number`、`title`、选课记录数 `enrollment`，按 `enrollment` 从多到少；官方未规定同人数的次序。题给查询没有保留零选课课程的要求。

```sql
SELECT "courses"."id", "courses"."department", "courses"."number", "courses"."title", COUNT(*) AS "enrollment"
FROM "courses"
JOIN "enrollments" ON "enrollments"."course_id" = "courses"."id"
WHERE "courses"."semester" = 'Fall 2023'
GROUP BY "courses"."id"
ORDER BY "enrollment" DESC;
```

### 典型查询 4：院系与学期筛选

找出 `Computer Science` 在 `Spring 2024` 的课程，依次输出课程 `id`、`department`、`number`、`title`，无额外排序。

```sql
SELECT "courses"."id", "courses"."department", "courses"."number", "courses"."title"
FROM "courses"
WHERE "courses"."department" = 'Computer Science'
AND "courses"."semester" = 'Spring 2024';
```

### 典型查询 5：课程满足的要求

找出 `Fall 2023` 的 `Advanced Databases` 对应要求，只输出要求 `name`。本次分析沿用官方给定的标量子查询，不改题意或预先断言其他数据集也只会匹配一个要求。

```sql
SELECT "requirements"."name"
FROM "requirements"
WHERE "requirements"."id" = (
    SELECT "requirement_id"
    FROM "satisfies"
    WHERE "course_id" = (
        SELECT "id"
        FROM "courses"
        WHERE "title" = 'Advanced Databases'
        AND "semester" = 'Fall 2023'
    )
);
```

### 典型查询 6：学生已满足的要求分类

对学生 `id = 8` 已选课程，按要求 `name` 分组，依次输出 `name`、对应课程计数 `courses`。本题按题给选课记录表示满足要求，不增加成绩或通过状态条件。

```sql
SELECT "requirements"."name", COUNT(*) AS "courses"
FROM "requirements"
JOIN "satisfies" ON "requirements"."id" = "satisfies"."requirement_id"
WHERE "satisfies"."course_id" IN (
    SELECT "course_id"
    FROM "enrollments"
    WHERE "enrollments"."student_id" = 8
)
GROUP BY "requirements"."name";
```

### 典型查询 7：标题前缀与学期

找出 `Fall 2023`、标题匹配 `History%` 的课程，依次输出 `department`、`number`、`title`，无额外排序。`%` 是任意长度后缀，不是查找标题任意位置含有 History。

```sql
SELECT "department", "number", "title"
FROM "courses"
WHERE "title" LIKE "History%"
AND "semester" = 'Fall 2023';
```

本地说明：最后一条保留官方原文的双引号 `"History%"`。本机 SQLite CLI 的兼容配置可执行；自己书写新 SQL 时字符串用单引号 `'History%'`。前缀匹配能否直接利用某个索引还受排序规则等影响，不能只见 LIKE 就保证加速。

## AI 拟题：可直接开始的验收情境

官方允许自由决定索引。为落实这个开放环节，假定你负责以上 7 条查询的读取性能，按以下步骤完成一次可复查的优化；这是本地 AI 拟题，不是官方额外限制。

1. 从原件复制一个临时库，运行全部 7 条题给查询，保存或在对话记录每条的计划、输出列和结果规模。
2. 试建候选索引，保持查询内容不变，至少让 3 条典型查询中的一个表访问步骤由无索引的表扫描变为索引搜索或覆盖索引访问。若本地版本已自动优化，对应提交已有计划及减少额外读取的证据，按实际计划讨论，不强求固定措辞。
3. 最终每个保留的索引都说明被哪条典型查询使用；至少做一次移除候选索引、重新比较 7 条计划的实验，避免保留没有作用的重复索引。
4. 把最终保留的索引创建语句写入空白 `indexes.sql`。重新复制新库，仅加载此文件，就应能重现最终方案。不要修改表结构、增加 UNIQUE 业务约束、删除数据或改写题给查询来达到目标。
5. 优化前后 7 条查询的列名与记录内容相同；未指定排序的查询按多重集合比较，第 3 条仍须选课数降序，同值行的相对次序不作要求。时间只作辅助证据，不要求固定毫秒数、固定倍数、特定索引名、唯一列顺序或彻底消除所有 SCAN/临时排序。

原始工作负载已在真实库只读执行，7 条均可运行。其列数依次为 2、2、5、4、1、2、3；行数依次为 32、28、1,281、59、1、3、16。这些是 AI 拟题的本地输入核验值，不是优化目标或答案。索引方案保持空白，尚待学习者设计；输入验证不是对索引作答的通过确认。

## 使用方式与建议

在本目录运行：

```sh
work_dir=$(mktemp -d /tmp/cs50-harvard.XXXXXX)
cp harvard.db "$work_dir/harvard.db"
sqlite3 -bail -header -column "$work_dir/harvard.db" < typical-queries.sql
sqlite3 -bail "$work_dir/harvard.db" < indexes.sql
sqlite3 "$work_dir/harvard.db"
```

交互终端可用 `.eqp on` 后 `.read typical-queries.sql`，显示每条查询的计划及结果；或逐条在 SELECT 前添加 `EXPLAIN QUERY PLAN`。`.timer on` 可辅助计时。比较前后时使用同一查询和同一份数据，不把热缓存当成索引收益。

试验中可用 `DROP INDEX "自己创建的索引名";` 移除候选，再建立其他方案。语句需替换成真实名字，不能删除整数主键。`VACUUM;` 只在事务结束后运行以回收空闲页，并不保证刚删一个小索引就明显缩小。

官方建议是先找计划中的扫描，再逐步减少不必要的索引：检查列是否重复、是否实际用于工作负载、移除后计划是否改变。复合索引有共享前导列时可能重复，但列顺序不同也可能服务不同访问方向，需看实际计划。

## 本地自测

原库有 `students` 50,000 行、`courses` 28,182 行、`enrollments` 1,600,000 行、`requirements` 3 行、`satisfies` 28,182 行。先检查输入完整性：

```sh
sqlite3 -readonly harvard.db 'PRAGMA integrity_check;'
sqlite3 -readonly harvard.db 'PRAGMA foreign_key_check;'
```

完整性结果应为 `ok`，外键检查无输出。开放题需结合功能不变、查询计划和索引成本复查，不能只按索引数量判对错。无需在线检查或提交工具。

## 来源与致谢

- [官方完整题目与演示入口](https://cs50.harvard.edu/sql/psets/5/your.harvard/)
- [Week 5 官方笔记](https://cs50.harvard.edu/sql/notes/5/)
- [SQLite 查询计划](https://www.sqlite.org/eqp.html)

原作 CS50 / Harvard University，中文整理及明确标示的 AI 情境依[课程许可](https://cs50.harvard.edu/sql/license/)与 [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。第三方 my.harvard 标志未复制。2026-10-23 核对。
