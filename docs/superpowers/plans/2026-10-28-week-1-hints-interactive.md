# Week 1 分层提示交互与多路径改写实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** 将 Week 1 四套 hints 改为可逐层展开、自检优先且容纳多路径的提示。

**Architecture:** 每题用 details 组织四至五层，每层展开前先要求学习者回答或运行中间检查；路径分支只解释方法差异，不提供完整 SQL。

**Tech Stack:** Markdown、SQLite、Python 3 标准库。

**Spec:** `docs/superpowers/specs/2026-10-28-week-1-hints-interactive-design.md`

## Global Constraints

- 只改四套 hints 与相关规则/偏好，不改题面、示例、setup、practice.db 和作答 SQL。
- 每题至少四层 details；无完整 SQL、无完整最终结果。
- 多路径只覆盖当前 Week 0～1 知识，不引入 EXISTS、CTE 或窗口函数。
- 在当前目录直接实施，不自动提交。

### Task 1：建立红色检查并改写 01

- [x] 编写临时检查器，断言 28 题均至少四层 details、含自答提示、无 SQL 代码块，并对 01 多路径题设置分支检查；运行当前版本应 FAIL。
- [x] 改写 01 六题，细化结果粒度、表与字段、中间检查，并为 IN/JOIN 等可行路径提供分支。
- [x] 运行 01 检查及原参考结果，确认提示中间值正确且未改作答。

### Task 2：改写 02～04

- [x] 改写 02 八题，详细比较名单粒度、去重/保留/共有/差集，并说明其他思路需保持相同语义。
- [x] 改写 03 六题，细化分组单位、两种计数、WHERE/HAVING 阶段与跨学期去重。
- [x] 改写 04 八题，细化空关联、ON/WHERE、并列最大值的两条路径和 FROM 子查询中间表。
- [x] 逐套运行参考验证与提示检查，核对所有中间计数。

### Task 3：同步规则与全量验收

- [x] 更新规范、GLOSSARY 和学习背景中的提示定义，移除“当前 hints 仍过粗”的旧事实。
- [x] 运行完整结构、14 示例、28 参考查询、数据库与提示交互检查。
- [x] 运行 git diff --check，并确认题目、示例、数据库和作答 SQL 未被本次改写修改。

### Task 4：为 28 个 SQL 增加需求拷问

- [x] 编写临时检查器，断言 28 个 SQL 均含需求拷问、结果粒度、输出列、来源表、起点、方法和空白回答区；当前版本应 FAIL。
- [x] 记录 01 已有 SQL 正文哈希，在四套按题型插入定制问题，保留已有 SQL 正文。
- [x] 更新入口、规范、GLOSSARY 和学习偏好，说明先回答再写 SQL。
- [x] 重跑全部提示、示例、参考结果和数据库验证，并核对 01 作答正文哈希不变。
