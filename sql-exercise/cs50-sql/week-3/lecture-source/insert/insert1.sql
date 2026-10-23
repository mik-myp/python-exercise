-- 演示向表中批量插入记录
-- 使用 mfa.db

-- 一次添加多件藏品
INSERT INTO "collections" ("title", "accession_number", "acquired") 
VALUES 
('Imaginative landscape', '56.496', NULL),
('Peonies and butterfly', '06.1899', '1906-01-01');

-- 作品资料：Imaginative landscape: https://collections.mfa.org/objects/318/imaginative-landscape?ctx=792f664e-1945-4e0e-9c34-1de7d932bf36&idx=14
-- 作品资料：Peonies and butterfly: https://collections.mfa.org/objects/8532/peonies-and-butterfly?ctx=26ebba4c-6b5c-4234-8e01-60eba690cd70&idx=65
