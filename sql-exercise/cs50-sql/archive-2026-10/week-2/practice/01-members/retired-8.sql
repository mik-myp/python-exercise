-- 第 8 题：从查询反查设计并保留数据增加推荐人字段
-- 请在下方自行作答：
ALTER TABLE "" ADD COLUMN  "referral_id" INTEGER
-- 不知道如何让它引用本表编号，视频没讲述，笔记也没有讲述


SELECT 
  COUNT(*),
  "id",
  "referral_id"
FROM "members";