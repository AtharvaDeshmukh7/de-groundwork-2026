-- Q1: DDL for the cumulative `actors` table
CREATE TYPE film_struct AS (
    film   TEXT,
    votes  INTEGER,
    rating REAL,
    filmid TEXT
);

CREATE TYPE quality_class AS ENUM ('star', 'good', 'average', 'bad');

CREATE TABLE actors (
    actorid       TEXT,
    actor         TEXT,
    films         film_struct[],   -- all films so far (cumulative)
    quality_class quality_class,   -- based on avg rating in most recent active year
    is_active     BOOLEAN,         -- made a film in current_year?
    current_year  INTEGER,
    PRIMARY KEY (actorid, current_year)
);
