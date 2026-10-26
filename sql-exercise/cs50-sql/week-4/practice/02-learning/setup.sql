-- AI 原创固定输入；重置本套预定对象，不改动作答文件。
PRAGMA foreign_keys = ON;
DROP VIEW IF EXISTS temp."cohort_report";
DROP VIEW IF EXISTS "learner_assessment";
DROP VIEW IF EXISTS "learners_without_scores";
DROP VIEW IF EXISTS "learner_module_means";
DROP VIEW IF EXISTS "scored_attempts";
DROP TABLE IF EXISTS "attempts";
DROP TABLE IF EXISTS "learners";
DROP TABLE IF EXISTS "modules";
CREATE TABLE "learners" (
    "id" INTEGER PRIMARY KEY, "name" TEXT NOT NULL, "cohort" TEXT NOT NULL
);
CREATE TABLE "modules" (
    "id" INTEGER PRIMARY KEY, "title" TEXT NOT NULL
);
CREATE TABLE "attempts" (
    "id" INTEGER PRIMARY KEY,
    "learner_id" INTEGER NOT NULL REFERENCES "learners"("id"),
    "module_id" INTEGER NOT NULL REFERENCES "modules"("id"),
    "score" INTEGER CHECK ("score" BETWEEN 0 AND 100)
);
INSERT INTO "learners" VALUES
(1,'Ada','A'),(2,'Bo','A'),(3,'Chen','B'),(4,'Dia','B'),(5,'Evan','B');
INSERT INTO "modules" VALUES (1,'SQL'),(2,'API'),(3,'Tests'),(4,'Ops');
INSERT INTO "attempts" VALUES
(1,1,1,100),(2,1,1,0),(3,1,2,80),(4,2,1,60),(5,2,2,NULL),
(6,3,1,90),(7,3,2,50),(8,3,2,70),(9,4,1,NULL),(10,4,2,0);
