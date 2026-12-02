-- ATL：根据 README 的官方要求，在下方编写建表语句。
-- 先明确每张表一行代表什么、记录身份与关系，再补充必要约束。

CREATE TABLE "passengers" (
  "id" INTEGER,
  "first_name" TEXT NOT NULL,
  "last_name" TEXT NOT NULL,
  "age" INTEGER NOT NULL CHECK ("age" >= 0),
  PRIMARY KEY ("id")
);

CREATE TABLE "airlines" (
  "id" INTEGER,
  "name" TEXT NOT NULL UNIQUE,
  PRIMARY KEY ("id")
);


CREATE TABLE "concourses" (
  "id" INTEGER,
  "name" TEXT NOT NULL UNIQUE CHECK ("name" IN ('A', 'B', 'C', 'D', 'E', 'F', 'T')),
  PRIMARY KEY ("id")
);

CREATE TABLE "flights" (
  "id" INTEGER,
  "airline_id" INTEGER NOT NULL,
  "number" INTEGER NOT NULL,
  "depart_code" TEXT NOT NULL,
  "arrive_code" TEXT NOT NULL,
  "expected_depart_time" TEXT NOT NULL,
  "expected_arrive_time" TEXT NOT NULL,
  PRIMARY KEY ("id"),
  FOREIGN KEY ("airline_id") REFERENCES "airlines" ("id")
);

CREATE TABLE "checkins" (
  "id" INTEGER,
  "passenger_id" INTEGER NOT NULL,
  "flight_id" INTEGER NOT NULL,
  "occur_time" TEXT NOT NULL,
  PRIMARY KEY ("id"),
  FOREIGN KEY ("passenger_id") REFERENCES "passengers" ("id"),
  FOREIGN KEY ("flight_id") REFERENCES "flights" ("id")
);

CREATE TABLE "airlinesconcourses" (
  "airline_id" INTEGER NOT NULL,
  "concourse_id" INTEGER NOT NULL,
  PRIMARY KEY ("airline_id", "concourse_id"),
  FOREIGN KEY ("airline_id") REFERENCES "airlines" ("id"),
  FOREIGN KEY ("concourse_id") REFERENCES "concourses" ("id")
);