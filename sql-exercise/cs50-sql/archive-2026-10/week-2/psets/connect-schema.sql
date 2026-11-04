CREATE TABLE "users" (
  "id" INTEGER,
  "first_name" TEXT NOT NULL,
  "last_name" TEXT NOT NULL,
  "user_name" TEXT NOT NULL UNIQUE,
  "password" TEXT NOT NULL,
  PRIMARY KEY ("id")
);


CREATE TABLE "schools" (
  "id" INTEGER,
  "name" TEXT NOT NULL UNIQUE,
  "type" TEXT NOT NULL,
  "location" TEXT NOT NULL,
  "founded_year" NUMERIC NOT NULL,
  PRIMARY KEY ("id")
);

CREATE TABLE "companies" (
  "id" INTEGER,
  "name" TEXT NOT NULL UNIQUE,
  "industry" TEXT NOT NULL,
  "location" TEXT NOT NULL,
  PRIMARY KEY ("id")
);

CREATE TABLE "users_with_users" (
  "id" INTEGER,
  "user1_id" INTEGER NOT NULL,
  "user2_id" INTEGER NOT NULL,

  PRIMARY KEY ("id"),
  FOREIGN KEY ("user1_id") REFERENCES "users" ("id"),
  FOREIGN KEY ("user2_id") REFERENCES "users" ("id"),

  CHECK ("user1_id" <> "user2_id")
);


CREATE TABLE "users_with_schools" (
  "id" INTEGER,
  "start_time" NUMERIC NOT NULL,
  "end_time" NUMERIC,
  "pursued" TEXT NOT NULL,
  "user_id" INTEGER NOT NULL,
  "school_id" INTEGER NOT NULL,
  PRIMARY KEY ("id"),
  FOREIGN KEY ("user_id") REFERENCES "users" ("id"),
  FOREIGN KEY ("school_id") REFERENCES "schools" ("id")
);

CREATE TABLE "users_with_companies" (
  "id" INTEGER,
  "start_time" NUMERIC NOT NULL,
  "end_time" NUMERIC,
  "title" TEXT NOT NULL,
  "user_id" INTEGER NOT NULL,
  "companie_id" INTEGER NOT NULL,
  PRIMARY KEY ("id"),
  FOREIGN KEY ("user_id") REFERENCES "users" ("id"),
  FOREIGN KEY ("companie_id") REFERENCES "companies" ("id")
);