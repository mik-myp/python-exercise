-- 演示更新作品的作者归属
-- 使用 mfa.db

-- 更新全部作品的作者（刻意错误示例，缺少 WHERE）
UPDATE "created" SET "artist_id" = (
    SELECT "id" FROM "artists"
    WHERE "name" = 'Li Yin'
);

-- 只更新原先作者不明的指定作品（正确示例）
UPDATE "created" SET "artist_id" = (
    SELECT "id" FROM "artists"
    WHERE "name" = 'Li Yin'
)
WHERE "collection_id" = (
    SELECT "id" FROM "collections"
    WHERE "title" = 'Farmers working at dawn'
);
