-- Union Square Donuts：根据 README 的官方要求，在下方编写建表语句。
-- 区分原料采购价、商品售价、商品与原料、订单与商品数量。

CREATE TABLE "customers" (
  "id" INTEGER,
  "first_name" TEXT NOT NULL,
  "last_name" TEXT NOT NULL,
  PRIMARY KEY ("id")
);

CREATE TABLE "ingredients" (
  "id" INTEGER,
  "kind" TEXT NOT NULL UNIQUE,
  "price" NUMERIC NOT NULL CHECK ("price" >= 0),
  "unit" TEXT NOT NULL,
  PRIMARY KEY ("id")
);

CREATE TABLE "donuts" (
  "id" INTEGER,
  "name" TEXT NOT NULL UNIQUE,
  "gluten_free" INTEGER NOT NULL CHECK ("gluten_free" IN (0, 1)),
  "price" NUMERIC NOT NULL CHECK ("price" >= 0),
  PRIMARY KEY ("id")
);



CREATE TABLE "ingredient_donuts" (
  "ingredient_id" INTEGER NOT NULL,
  "donut_id" INTEGER NOT NULL,
  PRIMARY KEY ("ingredient_id", "donut_id"),
  FOREIGN KEY ("ingredient_id") REFERENCES "ingredients" ("id"),
  FOREIGN KEY ("donut_id") REFERENCES "donuts" ("id")
);

CREATE TABLE "orders" (
  "id" INTEGER,
  "number" INTEGER NOT NULL UNIQUE,
  "customer_id" INTEGER NOT NULL,
  PRIMARY KEY ("id"),
  FOREIGN KEY ("customer_id") REFERENCES "customers" ("id")
);

CREATE TABLE "order_donuts" (
  "order_id" INTEGER NOT NULL,
  "donut_id" INTEGER NOT NULL,
  "quantity" INTEGER NOT NULL CHECK ("quantity" > 0),
  PRIMARY KEY ("order_id", "donut_id"),
  FOREIGN KEY ("order_id") REFERENCES "orders" ("id"),
  FOREIGN KEY ("donut_id") REFERENCES "donuts" ("id")
);