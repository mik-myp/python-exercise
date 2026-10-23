-- 演示按 ON DELETE 动作删除记录
-- 使用 mfa.db

-- 在外键删除动作为 CASCADE 时删除艺术家
DELETE FROM "artists" WHERE "name" = 'Unidentified artist';
