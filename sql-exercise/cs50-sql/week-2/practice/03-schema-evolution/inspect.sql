-- 提供的结构观察语句，不是第 7 题的逐行核对查询答案。
PRAGMA foreign_keys = ON;
PRAGMA foreign_keys;
PRAGMA table_info("checkins");
PRAGMA foreign_key_list("checkins");
PRAGMA foreign_key_check;
SELECT "name" FROM "sqlite_master" WHERE "type" = 'table' AND "name" IN ('checkins', 'visits');
