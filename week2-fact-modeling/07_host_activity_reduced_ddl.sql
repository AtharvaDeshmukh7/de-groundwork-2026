-- Q7: Monthly reduced fact – one row per host per month, one array slot per day
CREATE TABLE host_activity_reduced (
    month           DATE,
    host            TEXT,
    hit_array       BIGINT[],   -- COUNT(1) per day
    unique_visitors BIGINT[],   -- COUNT(DISTINCT user_id) per day
    PRIMARY KEY (month, host)
);
