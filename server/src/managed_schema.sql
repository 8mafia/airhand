-- Management data is deliberately separate from the legacy relay binding DB.
CREATE TABLE IF NOT EXISTS devices (
    id TEXT PRIMARY KEY CHECK(length(id)=64),
    reported_name TEXT NOT NULL,
    os TEXT NOT NULL,
    ip TEXT NOT NULL,
    first_seen INTEGER NOT NULL,
    last_seen INTEGER NOT NULL,
    label TEXT NOT NULL DEFAULT '',
    control_code INTEGER UNIQUE CHECK(control_code BETWEEN 100000 AND 999999),
    pairing_code TEXT CHECK(pairing_code IS NULL OR (length(pairing_code)=6 AND pairing_code NOT GLOB '*[^0-9]*')),
    enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)),
    revision INTEGER NOT NULL DEFAULT 0 CHECK(revision>=0),
    applied_revision INTEGER NOT NULL DEFAULT -1,
    last_online INTEGER,
    CHECK(enabled=0 OR (control_code IS NOT NULL AND pairing_code IS NOT NULL))
);
-- A retired code is never reassigned to another identity. This also prevents a
-- stale controller from accidentally connecting to a different device.
CREATE TABLE IF NOT EXISTS used_control_codes (
    code INTEGER PRIMARY KEY CHECK(code BETWEEN 100000 AND 999999),
    device_id TEXT NOT NULL REFERENCES devices(id)
);
CREATE TABLE IF NOT EXISTS audit (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    at INTEGER NOT NULL,
    device_id TEXT NOT NULL,
    action TEXT NOT NULL,
    old_code INTEGER,
    new_code INTEGER,
    revision INTEGER NOT NULL
);
