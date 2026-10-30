
-- *** The Lost Letter ***
-- 根据寄件地址和贺信内容线索定位包裹，查看它被放下时的扫描记录。
-- 记录中的 package_id 和 address_id 用于后续核对包裹及实际投放地点。
SELECT *
FROM scans
WHERE package_id = (
	SELECT packages.id
	FROM packages
	WHERE packages.contents LIKE '%congratulatory%' AND packages.from_address_id = (
		SELECT addresses.id
		FROM addresses
		WHERE addresses.address = '900 Somerville Avenue'
	)
) AND scans.action = 'Drop';

-- 用上一步查到的包裹编号 384 查看详情，核对物品内容及寄出、原定收件地址编号。
SELECT *
FROM  packages
WHERE packages.id = 384;

-- 用投放扫描中的地址编号 854，确认信件实际送达的地址及地点类型。
SELECT *
FROM addresses
WHERE addresses.id = 854;

-- 核对顾客口述的地址是否存在，排查 Finnegan 与实际地址 Finnigan 的拼写差异。
SELECT *
FROM addresses
WHERE addresses.address = '2 Finnegan Street';
-- *** The Devious Delivery ***
-- 根据没有寄件地址及与鸭子有关的物品线索定位包裹，查看全部扫描记录。
-- 结合各记录的时间和取放动作判断实际去向，不能只看原定收件地址。
SELECT *
FROM scans
WHERE scans.package_id = (
	SELECT packages.id
	FROM packages
	WHERE packages.from_address_id IS NULL AND packages.contents LIKE '%duck%'
)
ORDER BY scans.timestamp;

-- 用上一步定位到的包裹编号 5098 查看包裹详情，确认物品描述的英文原文。
SELECT *
FROM packages
WHERE packages.id = 5098;

-- 时间顺序显示包裹先从 123 Sesame Street 被取走，随后被放下，最后一次动作是 Drop。
-- 用最终放下包裹的扫描记录中的地址编号 348，确认实际地点及其类型。
SELECT * 
FROM addresses
WHERE addresses.id = 348;
-- *** The Forgotten Gift ***
-- 先根据寄出地址和原定收件地址定位礼物包裹，核对物品内容。
SELECT *
FROM packages
WHERE packages.from_address_id = (
	SELECT addresses.id
	FROM addresses
	WHERE addresses.address = '109 Tileston Street'
) AND packages.to_address_id = (
	SELECT addresses.id
	FROM addresses
	WHERE addresses.address = '728 Maple Place'
);

-- 再用定位到的包裹编号查询最后一次取走它的配送员姓名。
-- 按取件时间降序取第一条，用于核对礼物的当前持有人。
SELECT name
FROM drivers
WHERE drivers.id = (
	SELECT driver_id
	FROM scans
	WHERE package_id = (
		SELECT packages.id
		FROM packages
		WHERE packages.from_address_id = (
			SELECT addresses.id
			FROM addresses
			WHERE addresses.address = '109 Tileston Street'
		) AND packages.to_address_id = (
			SELECT addresses.id
			FROM addresses
			WHERE addresses.address = '728 Maple Place'
		)
	) AND "action" = 'Pick'
	ORDER BY timestamp DESC
	LIMIT 1
);
