-- 第 1 题：按 README 的表结构自行创建 members 表。
CREATE TABLE "members" (
  "id" INTEGER,
  "name" TEXT NOT NULL CHECK ("name" != ' '),
  "email" TEXT UNIQUE,
  "level" TEXT NOT NULL DEFAULT 'standard' CHECK ("level" IN ('standard', 'plus')),
  "credits" NUMERIC NOT NULL CHECK ("credits" >= 0) DEFAULT 0,
  PRIMARY KEY ("id")
)