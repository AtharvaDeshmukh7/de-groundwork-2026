-- Q2: DDL – active days per user per browser_type
CREATE TABLE user_devices_cumulated (
    user_id                  TEXT,
    browser_type             TEXT,
    device_activity_datelist DATE[],   -- dates the user was active on this browser
    date                     DATE,     -- snapshot date
    PRIMARY KEY (user_id, browser_type, date)
);
