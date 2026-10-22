-- 从官方随题数据库导出，仅供查看；无需执行建表。

CREATE TABLE "districts" (
    "id" INTEGER,
    "name" TEXT,
    "type" TEXT,
    "city" TEXT,
    "state" TEXT,
    "zip" TEXT,
    PRIMARY KEY("id")
);

CREATE TABLE "expenditures" (
    "id" INTEGER,
    "district_id" INTEGER,
    "pupils" INTEGER,
    "per_pupil_expenditure" NUMERIC,
    PRIMARY KEY("id"),
    FOREIGN KEY("district_id") REFERENCES "districts"("id")
);

CREATE TABLE "graduation_rates" (
    "id" INTEGER,
    "school_id" INTEGER,
    "graduated" NUMERIC,
    "dropped" NUMERIC,
    "excluded" NUMERIC,
    PRIMARY KEY("id"),
    FOREIGN KEY("school_id") REFERENCES "schools"("id")
);

CREATE TABLE "schools" (
    "id" INTEGER,
    "district_id" INTEGER,
    "name" TEXT,
    "type" TEXT,
    "city" TEXT,
    "state" TEXT,
    "zip" TEXT,
    PRIMARY KEY("id"),
    FOREIGN KEY("district_id") REFERENCES "districts"("id")
);

CREATE TABLE "staff_evaluations" (
    "id" INTEGER,
    "district_id" INTEGER,
    "evaluated" NUMERIC,
    "exemplary" NUMERIC,
    "proficient" NUMERIC,
    "needs_improvement" NUMERIC,
    "unsatisfactory" NUMERIC,
    PRIMARY KEY("id"),
    FOREIGN KEY("district_id") REFERENCES "districts"("id")
);
