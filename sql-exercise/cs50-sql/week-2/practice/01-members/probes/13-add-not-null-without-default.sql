.bail off
-- 观察探针：应失败。注意错误信息说明了什么。
-- 结构修改失败不会留下变化，无需回滚。
ALTER TABLE "members" ADD COLUMN "nickname" TEXT NOT NULL;
