.bail off
-- 观察探针：应失败。注意错误信息指出了什么依赖。
-- 结构修改失败不会留下变化，无需回滚。
ALTER TABLE "checkins" DROP COLUMN "member_id";
