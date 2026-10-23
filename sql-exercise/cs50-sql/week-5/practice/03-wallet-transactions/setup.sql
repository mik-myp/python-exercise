-- AI 原创固定输入。重置钱包与转账记录；仅用于本套独立临时库。
PRAGMA foreign_keys = ON;
BEGIN;
DROP TABLE IF EXISTS "transfers";
DROP TABLE IF EXISTS "wallets";
CREATE TABLE "wallets" (
    "id" INTEGER PRIMARY KEY,
    "owner" TEXT NOT NULL,
    "balance_cents" INTEGER NOT NULL CHECK ("balance_cents" >= 0)
);
CREATE TABLE "transfers" (
    "id" INTEGER PRIMARY KEY,
    "from_wallet" INTEGER NOT NULL REFERENCES "wallets"("id"),
    "to_wallet" INTEGER NOT NULL REFERENCES "wallets"("id"),
    "amount_cents" INTEGER NOT NULL CHECK ("amount_cents" > 0),
    CHECK ("from_wallet" <> "to_wallet")
);
INSERT INTO "wallets" VALUES
    (1, 'Lin', 1000), (2, 'Mei', 400), (3, 'Kai', 0), (4, 'Lin', 1000);
COMMIT;
