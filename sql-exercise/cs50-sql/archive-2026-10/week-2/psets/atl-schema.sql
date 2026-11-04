CREATE TABLE "passengers"(
  "id" INTEGER,
  "first_name" TEXT NOT NULL,
  "last_name" TEXT NOT NULL,
  "age" INTEGER NOT NULL,
  PRIMARY KEY ("id")
);

CREATE TABLE "checkins"(
  "id" INTEGER,
  "passenger_id" INTEGER NOT NULL,
  "created_at" NUMERIC NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "flight_id" INTEGER NOT NULL,
  PRIMARY KEY ("id"),
  FOREIGN KEY ("passenger_id") REFERENCES "passengers" ("id"),
  FOREIGN KEY ("flight_id") REFERENCES "flights" ("id")
);

CREATE TABLE "airlines" (
    "id" INTEGER,
    "name" TEXT NOT NULL UNIQUE,
    PRIMARY KEY ("id")
);

CREATE TABLE "airline_concourses" (
    "airline_id" INTEGER NOT NULL,
    "concourse" TEXT NOT NULL
        CHECK ("concourse" IN ('A', 'B', 'C', 'D', 'E', 'F', 'T')),

    PRIMARY KEY ("airline_id", "concourse"),
    FOREIGN KEY ("airline_id") REFERENCES "airlines" ("id")
);

CREATE TABLE "flights"(
  "id" INTEGER,
  "code" TEXT NOT NULL,
  "airline_id" INTEGER NOT NULL,
  "departure_code" TEXT NOT NULL,
  "arrival_code" TEXT NOT NULL,
  "departure_time" NUMERIC NOT NULL,
  "arrival_time" NUMERIC NOT NULL,
  PRIMARY KEY ("id"),
  FOREIGN KEY ("airline_id") REFERENCES "airlines" ("id")
);