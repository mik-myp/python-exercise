-- AI 原创中文练习，第 7 题：近期作品达到门槛的作者
-- 只统计 published_year 至少为 2021 的作品，找出此范围内至少有 2 部不同作品的作者。每行代表一位作者，NULL 年份不属于此范围；同名作者分开。列依次为 authors.id AS author_id、name AS author_name、范围内作品数 AS recent_book_count。先按 recent_book_count 降序，再按 author_id 升序，无数量上限。

