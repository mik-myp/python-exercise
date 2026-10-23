-- AI 拟题；作答留空。
-- 映射身份后写入最终表
-- 
-- 在 `6.sql` 用 INSERT SELECT，把状态为 `OK` 且代码能匹配 `stations` 的全部行转入 `readings`。用代码找站点编号，不能硬编码 NORTH／SOUTH 的编号；保留缺测为 NULL，目标 `id` 自动分配。插入输入按采样时间升序、站点代码升序。
-- 
-- 随后查询目标表的 `id, station_id, sampled_at, concentration`，按 `id` 升序，6 行 4 列；不要修改中转表或站点表。

-- 在下方编写 SQL：

