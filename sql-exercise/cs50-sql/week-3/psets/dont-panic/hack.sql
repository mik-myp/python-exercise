-- Don’t Panic!：根据 README 的三个官方目标，在下方编写 SQL。
-- 先读取真实 schema 与触发器，再决定操作顺序；仅用于本题的临时数据库副本。
-- 1
UPDATE "users"
SET "password" = '982c0381c279d139fd221fce974916e7'
WHERE "username" = 'admin';

-- 2
-- DELETE FROM "user_logs"
-- WHERE "old_username" = 'admin' AND "type" = 'update';

-- 3

UPDATE "user_logs"
SET "new_password" = (
  SELECT "password"
  FROM "users"
  WHERE "username" = 'emily33'
)
WHERE "type" = 'update' AND "old_username" = 'admin';
