SELECT "name", "city"
FROM "schools"
WHERE "type" = 'Public School'
EXCEPT
SELECT "name", "city"
FROM "schools"
WHERE "type" = 'Charter School';