-- 演示受约束限制的删除
-- 使用 mfa.db

-- 刻意触发外键约束错误
DELETE FROM "artists" WHERE "name" = 'Unidentified artist';

-- 用固定编号删除艺术家与作品的关联
DELETE FROM "created" WHERE "artist_id" = 3;

-- 用子查询定位编号并删除艺术家与作品的关联
DELETE FROM "created" WHERE "artist_id" = (
    SELECT "id" FROM "artists" WHERE "name" = 'Unidentified artist'
);

-- 删除艺术家记录本身
DELETE FROM "artists" WHERE "name" = 'Unidentified artist';
