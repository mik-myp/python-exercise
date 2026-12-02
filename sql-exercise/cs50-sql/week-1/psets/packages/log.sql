-- Packages：请在下方记录调查步骤的查询与用途。
-- 每步写清：查询 + 这一步想确认什么；结论填到 answers.txt。

-- 案件一

SELECT *
FROM addresses
WHERE addresses.address = '900 Somerville Avenue';

SELECT * 
FROM packages
WHERE from_address_id = 432 AND contents LIKE '%congratulatory%';

SELECT *
FROM addresses
WHERE id = 854;

-- 案件二
SELECT *
FROM packages
WHERE from_address_id IS NULL;

SELECT *
FROM scans
WHERE package_id = 5098;

SELECT *
FROM addresses
WHERE id = 348;

-- 案件二，多表 JOIN
SELECT 
  packages.contents,
  scans.action,
  scans.timestamp,
  addresses.address,
  addresses.type
FROM scans
JOIN packages ON scans.package_id = packages.id
JOIN addresses ON scans.address_id = addresses.id
WHERE packages.from_address_id IS NULL
ORDER BY scans.timestamp ASC;

-- 案件三
SELECT *
FROM packages
WHERE from_address_id = 9873;

SELECT *
FROM addresses
WHERE address = '728 Maple Place';

SELECT *
FROM addresses
WHERE address = '109 Tileston Street';

SELECT *
FROM scans
WHERE package_id = 9523;

SELECT *
FROM drivers
WHERE id = 17;