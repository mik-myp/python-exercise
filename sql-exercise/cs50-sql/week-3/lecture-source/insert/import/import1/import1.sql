-- 将不含主键的 CSV 经中转表导入现有表

.import --csv mfa.csv temp

INSERT INTO "collections" ("title", "accession_number", "acquired") 
SELECT "title", "accession_number", "acquired" FROM "temp";

DROP TABLE "temp";