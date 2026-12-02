-- Happy to Connect：根据 README 的官方要求，在下方编写建表语句。
-- 注意双向联系、经历的起止日期和同一人多段经历。

CREATE TABLE "users" (
  "id" INTEGER,
  "first_name" TEXT NOT NULL,
  "last_name" TEXT NOT NULL,
  "username" TEXT NOT NULL UNIQUE,
  "password" TEXT NOT NULL,
  PRIMARY KEY ("id")
);

CREATE TABLE "schools" (
  "id" INTEGER,
  "name" TEXT NOT NULL,
  "type" TEXT NOT NULL,
  "location" TEXT NOT NULL,
  "establish_year" INTEGER NOT NULL,
  PRIMARY KEY ("id")
) ;

CREATE TABLE "companies" (
  "id" INTEGER,
  "name" TEXT NOT NULL,
  "location" TEXT NOT NULL,
  "industry" TEXT NOT NULL,
  PRIMARY KEY ("id")
);

CREATE TABLE "user_connections" (
  "user_a_id" INTEGER NOT NULL,
  "user_b_id" INTEGER NOT NULL,
  PRIMARY KEY ("user_a_id", "user_b_id"), 
  CHECK ("user_a_id" < "user_b_id"),
  FOREIGN KEY ("user_a_id") REFERENCES "users" ("id"),
  FOREIGN KEY ("user_b_id") REFERENCES "users" ("id")
);

CREATE TABLE "user_schools" (
  "id" INTEGER,
  "user_id" INTEGER NOT NULL,
  "school_id" INTEGER NOT NULL,
  "start_date" TEXT NOT NULL,
  "end_date" TEXT,
  "degree_type" TEXT NOT NULL,
  PRIMARY KEY ("id"),
  FOREIGN KEY ("user_id") REFERENCES "users" ("id"),
  FOREIGN KEY ("school_id") REFERENCES "schools" ("id")
);

CREATE TABLE "user_companies" (
  "id" INTEGER,
  "user_id" INTEGER NOT NULL,
  "company_id" INTEGER NOT NULL,
  "start_date" TEXT NOT NULL,
  "end_date" TEXT,
  "title" TEXT NOT NULL,
  PRIMARY KEY ("id"),
  FOREIGN KEY ("user_id") REFERENCES "users" ("id"),
  FOREIGN KEY ("company_id") REFERENCES "companies" ("id")
);