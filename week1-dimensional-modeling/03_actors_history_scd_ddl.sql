-- Q3: DDL for SCD Type 2 table
CREATE TABLE actors_history_scd (
    actorid       TEXT,
    actor         TEXT,
    quality_class quality_class,
    is_active     BOOLEAN,
    start_year    INTEGER,
    end_year      INTEGER,
    current_year  INTEGER,   -- snapshot this SCD version was built for
    PRIMARY KEY (actorid, start_year, current_year)
);
