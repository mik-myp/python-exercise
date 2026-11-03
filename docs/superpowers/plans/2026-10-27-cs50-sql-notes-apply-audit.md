# CS50 SQL Week 0–6 笔记按审计结论重构计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Apply `sql-exercise/cs50-sql/官方笔记对比与笔记重规划.md` to the Week 0–6 study notes without turning them into 1:1 official translations.

**Architecture:** Keep each week as an executable study guide: problem outcome, source map, lecture checkpoints, core concepts, expected errors, cross-week connection, and active recall. Move exhaustive execution/correction evidence to compact project indexes or the existing lecture-source READMEs.

**Tech Stack:** Markdown, SQLite-focused SQL examples, MySQL/PostgreSQL comparisons for Week 6.

**Spec:** `sql-exercise/cs50-sql/官方笔记对比与笔记重规划.md`

## Global Constraints

- Do not create an official-notes translation.
- Preserve official Week 0–6 core-topic coverage.
- Keep each main note readable and ideally between 250 and 400 lines.
- Keep source files as execution anchors, not content to copy wholesale.
- Preserve database-document corrections already established in the notes.
- Do not modify learner Pset/Practice answers or the unrelated Week 0 practice/review changes in the worktree.

## Task 1 — Project-level indexes

**Files:**
- Create: `sql-exercise/cs50-sql/官方覆盖矩阵.md`
- Create: `sql-exercise/cs50-sql/源码执行地图.md`

**Steps:**
- [x] Build an official-heading-to-local-note/source mapping for Week 0–6.
- [x] Build a compact source execution map by week and execution mode.
- [x] Link the indexes from each weekly note.

## Task 2 — Week 0 note

**Files:**
- Modify: `sql-exercise/cs50-sql/week-0/notes/note.md`

**Steps:**
- [x] Reorganize into the seven-part weekly skeleton.
- [x] Compress repeated result narration and terminal/setup detail.
- [x] Retain query semantics, source checkpoints, and 2–4 observation exercises.

## Task 3 — Week 1 note

**Files:**
- Modify: `sql-exercise/cs50-sql/week-1/notes/note.md`

**Steps:**
- [x] Reorganize into the seven-part weekly skeleton.
- [x] Compress exhaustive JOIN/set/group output walkthroughs while preserving row-count semantics and boundaries.
- [x] Retain database-switch and source-checkpoint guidance.

## Task 4 — Week 2 note

**Files:**
- Modify: `sql-exercise/cs50-sql/week-2/notes/note.md`

**Steps:**
- [x] Reorganize into the seven-part weekly skeleton.
- [x] Keep schema snapshots distinct from migrations.
- [x] Retain affinity, key, constraint, and ALTER boundaries.

## Task 5 — Week 3 note

**Files:**
- Modify: `sql-exercise/cs50-sql/week-3/notes/note.md`

**Steps:**
- [x] Reorganize around the write-operation lifecycle.
- [x] Compress source-discovery notes while keeping execution prerequisites.
- [x] Retain insert/import/delete/update/trigger/soft-delete semantics.

## Task 6 — Week 4 note

**Files:**
- Modify: `sql-exercise/cs50-sql/week-4/notes/note.md`

**Steps:**
- [x] Reorganize around view lifecycle and query reuse.
- [x] Retain temporary view/CTE, partition, access-control, and INSTEAD OF boundaries.
- [x] Link source execution details instead of repeating them at length.

## Task 7 — Week 5 note

**Files:**
- Modify: `sql-exercise/cs50-sql/week-5/notes/note.md`

**Steps:**
- [x] Reorganize around optimization experiments and transaction/concurrency boundaries.
- [x] Retain EXPLAIN, index trade-offs, partial index, VACUUM, rollback, lock, and WAL distinctions.
- [x] Keep multi-connection source guidance compact.

## Task 8 — Week 6 note

**Files:**
- Modify: `sql-exercise/cs50-sql/week-6/notes/note.md`

**Steps:**
- [x] Reorganize around migration, scaling, access control, and injection.
- [x] Retain client/server/SQL command distinctions and dialect boundaries.
- [x] Compress exhaustive type tables to decision-oriented comparisons.

## Task 9 — Verification

**Steps:**
- [x] Verify all seven notes use the required skeleton sections.
- [x] Verify line counts and links.
- [x] Verify official coverage through the matrix.
- [x] Run Markdown consistency checks and inspect the full diff.
- [x] Confirm no learner answer files were modified by this task.

## Execution and verification record

- 2026-10-27: Applied the report to Week 0–6 notes and added the two project-level indexes.
- Structure check: all seven notes contain the seven required sections plus official-source licensing; all are 285–337 lines.
- Link/media check: all local Markdown links and embedded media resolve.
- Official-heading check: every official Week 0–6 h2/h3 topic except `Questions` and `Fin` appears in the coverage matrix.
- Heading mapping check: matrix core-concept references resolve to exact weekly note headings.
- SQLite spot checks passed for Week 0 counts, Week 1 join row counts, Week 2 affinity/schema snapshots, Week 3 insert/constraint/FK/soft-delete semantics, Week 4 view/soft-delete semantics, and Week 5 plans/transactions. Week 1 `sets.sql` and Week 4 CTE source errors were confirmed as documented official/source issues; corrected note snippets were used where applicable.
- `git diff --check` passed for all modified note and index files. Existing learner practice/review changes were not touched.
