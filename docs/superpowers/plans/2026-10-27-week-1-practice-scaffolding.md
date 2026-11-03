# Week 1 Practice 循序渐进重写实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 将 Week 1 四套 Practice 重写为共用数据、示例先行、每题一个新增判断点的循序渐进练习。

**Architecture:** 四套使用同一套学生—课程—选课三表脚手架，每套由 README 题目、examples.md 教学示例、hints.md 分层提示和空白编号 SQL 组成。每套在临时 SQLite 数据库中用独立参考实现验证，最终用临时结构检查器核对四套数量、链接、空白作答和提示边界。

**Tech Stack:** Markdown、SQLite、Python 3 标准库。

**Spec:** `docs/superpowers/specs/2026-10-27-week-1-practice-scaffolding-design.md`

## Global Constraints

- 重写 Week 1 Practice 全部四套，旧题、旧作答和旧通过状态不沿用；官方 Psets 不变。
- 每题只新增一个判断点；每种新方法采用“示例题 → 相近独立练习 → 方法选择练习”。
- 独立题面只写目标；hints.md 不含完整 SQL 或最终查询结果；examples.md 的 SQL 只能是教学示例，不能回答任何编号独立题。
- 只用 Week 0～1 已学知识，不引入窗口函数、复杂 CTE 或后续周内容。
- 独立练习参考实现、验证脚本、临时数据库和结果明细只放项目外临时目录。
- 工作区已有未提交修改；不重置无关文件，不自动提交。

## Review Focus

1. **结果粒度：** 集合两侧列和一行含义必须一致，同名学生不能因只选姓名而合并；由 Task 3 的完整结果比对覆盖。
2. **NULL 与状态：** 空成绩仍算完成，退课不算完成；由 Task 1 数据检查和 Task 2～5 参考结果覆盖。
3. **空关联：** 没有选课的学生和没有学生的课程必须保留为 0；由 Task 5 的 LEFT JOIN 与 ON/WHERE 对照验证覆盖。
4. **重复计数：** JOIN 后作品、课程或选课记录不能被报名行数扇出重复计算；由 Task 4～5 的分组结果和手算结果覆盖。
5. **挑战递进：** 并列和两层汇总只能在已练分组、子查询和 LEFT JOIN 后出现；由 Task 5 的难度清单和示例—题目对应检查覆盖。

---

### Task 1：共用数据与红色结构基线

**Files:**
- Create: `sql-exercise/cs50-sql/week-1/practice/shared-schema.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/practice.db`（本地文件，沿用现有 `.gitignore`）
- Create: `sql-exercise/cs50-sql/week-1/practice/01-join-and-subquery/setup.sql`
- Create: `sql-exercise/cs50-sql/week-1/practice/02-set-operations/setup.sql`
- Create: `sql-exercise/cs50-sql/week-1/practice/03-group-and-having/setup.sql`
- Create: `sql-exercise/cs50-sql/week-1/practice/04-left-join-and-challenges/setup.sql`
- 项目外：`$TMPDIR/week-1-scaffolding/check_practice.py`

**Interfaces:**
- Produces: `students(id, name)`、`courses(id, name)`、`enrollments(student_id, course_id, term, status, grade)`；后续四套只使用这些表。
- Produces: 临时检查器命令 `python3 "$TMPDIR/week-1-scaffolding/check_practice.py"`，检查目录、题数、文件和空白作答。

- [x] **Step 1：编写临时结构检查器并运行红色基线**

断言四套新目录分别含 6、8、6、8 题，每套有 README、examples、hints、setup 和连续空白编号 SQL。当前旧目录不满足，预期 FAIL 且原因是缺少新结构，不是检查器异常。

- [x] **Step 2：编写共用 schema 说明和固定数据**

使用少量可手算数据，明确主外键和一行含义；覆盖同名学生、NULL 成绩、退课、两个学期、无选课学生、无学生课程及可形成并列的完成记录。四套 setup 内容一致并可独立重建三表。

- [x] **Step 3：生成 practice.db 并验证数据前提**

由同一 canonical setup 生成 `practice.db`，在临时库运行四套 setup，核对三者的行数、外键、关键边界记录和后续题目所需的非空/空结果一致。数据库只含三表和固定数据，不含编号作答或参考结果；若某边界只服务一套，也保持数据简单，不增加无关表或字段。

### Task 2：重写 01 子查询与 JOIN 基础

**Files:**
- Create: `sql-exercise/cs50-sql/week-1/practice/01-join-and-subquery/README.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/01-join-and-subquery/examples.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/01-join-and-subquery/hints.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/01-join-and-subquery/1.sql`～`6.sql`
- 项目外：本套参考实现与预期结果

- [x] **Step 1：编写三个学习单元**

依次覆盖 IN 候选编号、两表 JOIN 取字段、IN/JOIN 方法选择。每单元含一个完整示例、一个相近独立题、一个方法选择题；独立题不同时加入分组或集合运算。

- [x] **Step 2：编写分层提示和空白作答**

每题提示按结果一行、起点表、方法结构、中间结果、条件位置展开；核对示例 SQL 不直接回答编号题，1～6.sql 只有题号注释和作答提示。

- [x] **Step 3：运行参考验证与难度检查**

在临时库逐题比对完整结果，特别检查多值子查询不能用 `=`、JOIN 的行数变化和同名学生。逐项确认第 2～6 题只新增已设计的一个判断点。

### Task 3：重写 02 集合运算

**Files:**
- Create: `sql-exercise/cs50-sql/week-1/practice/02-set-operations/README.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/02-set-operations/examples.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/02-set-operations/hints.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/02-set-operations/1.sql`～`8.sql`
- 项目外：本套参考实现与预期结果

- [x] **Step 1：编写四个学习单元**

依次覆盖 UNION、UNION ALL、INTERSECT、EXCEPT；每单元两题，所有集合两侧输出学生编号和姓名或其他一致列，不在本套引入 GROUP BY/HAVING。

- [x] **Step 2：编写提示并检查题面不泄露方法**

README 只描述“合并去重、保留全部、两者都有、左有右无”等目标，不直接写集合关键字；hints 才解释如何比较两个结果集。

- [x] **Step 3：验证完整集合结果**

逐题核对行数、顺序要求、整行去重、同名不同编号、同学期条件和 EXCEPT 左右顺序；确认没有仅因换筛选值形成的无意义重复题。

### Task 4：重写 03 分组与 HAVING

**Files:**
- Create: `sql-exercise/cs50-sql/week-1/practice/03-group-and-having/README.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/03-group-and-having/examples.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/03-group-and-having/hints.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/03-group-and-having/1.sql`～`6.sql`
- 项目外：本套参考实现与预期结果

- [x] **Step 1：编写三个学习单元**

依次覆盖单表 GROUP BY、WHERE/HAVING 的阶段差异、已学 JOIN 与 GROUP BY 组合。示例先说清一组和结果一行，再写聚合与筛选。

- [x] **Step 2：编写分层提示和空白作答**

提示帮助判断按什么分组、哪些条件筛输入行、哪些条件筛组；不提前加入 LEFT JOIN、空关联、并列或两层汇总。

- [x] **Step 3：验证分组单位与边界**

逐题核对学期和课程没有错误合并、COUNT(*) 与 COUNT(grade) 的含义、空成绩完成记录及 HAVING 数量条件；比对 JOIN 前后行数和最终完整结果。

### Task 5：重写 04 LEFT JOIN 与最后挑战

**Files:**
- Create: `sql-exercise/cs50-sql/week-1/practice/04-left-join-and-challenges/README.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/04-left-join-and-challenges/examples.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/04-left-join-and-challenges/hints.md`
- Create: `sql-exercise/cs50-sql/week-1/practice/04-left-join-and-challenges/1.sql`～`8.sql`
- 项目外：本套参考实现、中间结果与预期结果

- [x] **Step 1：先完成 LEFT JOIN 和 ON/WHERE 学习单元**

用两题练无匹配保留与 0，再用两题对比条件位置；示例明确左表、连接条件、保留行筛选条件和 COUNT(column) 为 0 的原因。

- [x] **Step 2：再完成方法组合与两个最终挑战**

用已练方法处理跨学期等简单重复计数，再分别练并列第一和两层汇总。并列示例首次教授“分组计数后取最大值”，两层汇总示例首次教授 `FROM` 子查询；挑战示例必须展示可核对的中间统计表，独立题提示先要求中间结果，不要求一次写完整查询。

- [x] **Step 3：验证空关联、并列和统计单位**

完整核对零记录、ON/WHERE 对照、重复计数、全部并列者和两层平均；确认没有已举办/已完成条件被错误用于排除应保留的零记录。

### Task 6：导航、规则、状态与全量验收

**Files:**
- Modify: `sql-exercise/cs50-sql/week-1/practice/README.md`
- Modify: `规范.md`
- Modify: `学习背景.md`
- Modify: `学习路线.md`（仅仍有旧结构引用的条目）
- Modify: `GLOSSARY.md`
- Remove: `sql-exercise/cs50-sql/week-1/practice/01-library/`
- Remove: `sql-exercise/cs50-sql/week-1/practice/02-course-enrollment/`
- Remove: `sql-exercise/cs50-sql/week-1/practice/03-community-events/`
- Remove: `sql-exercise/cs50-sql/week-1/practice/04-shop-orders/`
- 项目外：最终验证报告

- [x] **Step 1：更新入口和操作规范**

入口说明四套新顺序、示例—独立—方法选择的使用方法和 28 道独立练习，并说明可直接在可视化客户端打开 `practice.db` 运行编号 SQL 自测；规范记录 Week 1 的相近迁移练习、examples/hints 分工和完整解答边界，不影响其他周或官方 Psets。

- [x] **Step 2：重置学习状态**

将 Week 1 Practice 记为四套新题已准备、待作答，旧通过结论不沿用；当前困难记录为无法形成查询起点而非题量。路线同步共用场景和暂缓多对多去重加总的实际变化，不把资料准备写成学习者掌握。

- [x] **Step 3：运行全量结构和结果验证**

运行临时检查器及四套参考实现，预期 6+8+6+8=28 题全部通过参考核验，并在 `practice.db` 中重跑全部参考查询、比对 setup 的 schema 与固定数据；扫描链接、编号、空白 SQL、示例与提示，确认 hints 无完整解答、独立答案未进入项目。

- [x] **Step 4：检查难度与最终差异**

逐套确认第一题可从一个判断点开始、每题只有一个新增判断点、后续只组合已练方法、两个挑战位于最后。运行 `git diff --check` 并审查目标路径差异，确认官方 Psets 和无关文件未改。

- [x] **Step 5：使用 verification-before-completion 复核**

重新运行完整验证命令并读取输出；只有结构、参考结果、空白作答和文档状态全部有新鲜证据时，才报告四套重写完成。
