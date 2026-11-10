# SQLAlchemy Stage 2 Replay Restructure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild Stage 2 as a replayable, beginner-appropriate SQLAlchemy curriculum whose database structure, scripts, and handouts introduce one concept at a time.

**Architecture:** Use one PostgreSQL database (`sqlalchemy_stage2`) with explicitly named versioned practice tables. Early scripts use single-table models without foreign keys; later scripts introduce the relational model. A reset script makes the sequence reproducible from an empty schema, while handouts follow the reader's actual knowledge boundary.

**Tech Stack:** Python 3.13, SQLAlchemy 2.1.6, psycopg 3, PostgreSQL 18, Markdown handouts. Alembic is intentionally absent and is reintroduced only when a real schema-evolution requirement returns.

**Spec:** This plan responds to the learner's 2026-11-10 requirements: allow complete replay from zero, allow full restructuring, preserve the current learner profile, progress gradually, and review the documents from that reader's perspective after completion.

## Global Constraints

- Current learning database is only `sqlalchemy_stage2`.
- `sqlalchemy_stage2_relations` is historical and never used by new scripts.
- No Alembic files or dependency in the current Stage 2 project.
- Core learner code remains learner-authored; this restructuring changes AI-created scaffolding, demonstration scripts, and handouts.
- New concepts must be explained before scripts require them.
- Each script must state its prerequisite and what it changes in the database.
- Reader profile: frontend-experienced beginner, basic Python, rebuilding SQL/database fundamentals, familiar with basic SQLAlchemy exposure but weak in transaction/object timing and relationships.

## Review Focus

- A reader who has not learned `ForeignKey` must not encounter `book_id` in earlier scripts.
- A reader who has not learned constraints must not meet `CheckConstraint` or `UniqueConstraint` in the first model.
- Every replay run must leave the same schema and clean data state.
- A script must fail safely if its prerequisite table does not exist.
- Handouts must distinguish model intent, actual database DDL, SQL timing, and in-memory object state.

### Task 1: Define Replay Schema and Reset Script

**Files:**
- Create: `sqlalchemy-exercise/unit-2/00_reset_database.py`
- Create: `sqlalchemy-exercise/unit-2/schema_stages.py`
- Modify: `sqlalchemy-exercise/unit-2/db.py`

**Interfaces:**
- Produces `reset_database(engine: Engine) -> None`.
- Produces staged declarative models: `BaseNote`, `RatingNote`, `SourceNote`, `Book`, `ReadingNote`.
- Produces table names `base_reading_notes`, `rating_reading_notes`, `source_reading_notes`, `books`, `reading_notes`.

### Task 2: Reorder Practice Scripts by Knowledge Boundary

**Files:**
- Modify: `sqlalchemy-exercise/unit-2/03_models.py` through `14_recovery_and_query.py`

**Interfaces:**
- Scripts `03`–`06` use single-table staged models only.
- Scripts `07`–`14` use `Book` and `ReadingNote` only after foreign keys are introduced.
- Every script checks or creates only its prerequisite.

### Task 3: Rewrite Stage 2 Handouts for Replay

**Files:**
- Modify: `sqlalchemy-exercise/阶段2/README.md`
- Modify: `sqlalchemy-exercise/阶段2/01-项目基座与配置.md`
- Modify: `sqlalchemy-exercise/阶段2/02-结构约束与迁移.md`
- Modify: `sqlalchemy-exercise/阶段2/03-事务边界与失败恢复.md`
- Modify: `sqlalchemy-exercise/学习过程.md`

**Interfaces:**
- Handouts state current reader knowledge, replay command, script order, table stage, and non-goals.
- Alembic is described only as postponed future content, not as an active requirement.

### Task 4: Replay and Verify

**Files:**
- Verify all `00`–`14` scripts and PostgreSQL structure.

**Interfaces:**
- `00_reset_database.py` can run repeatedly.
- Running `01`–`14` after reset completes without model/schema mismatch.
- Final database contains exactly the staged tables.

### Task 5: Reader-Profile Review

**Files:**
- Modify any handout section that assumes unexplained concepts.

**Interfaces:**
- Review checklist: concept order, first-use explanation, terminology, SQL timing, object state, transaction boundary, and failure path.
