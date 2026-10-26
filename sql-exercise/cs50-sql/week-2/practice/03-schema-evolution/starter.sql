-- AI 提供的旧版本结构，仅作改表练习的起点；不含迁移答案。
CREATE TABLE "members" (
    "id" INTEGER PRIMARY KEY,
    "name" TEXT NOT NULL
);
CREATE TABLE "visits" (
    "id" INTEGER PRIMARY KEY,
    "member_id" INTEGER NOT NULL,
    "note" TEXT,
    "legacy_code" TEXT,
    FOREIGN KEY ("member_id") REFERENCES "members" ("id")
);
