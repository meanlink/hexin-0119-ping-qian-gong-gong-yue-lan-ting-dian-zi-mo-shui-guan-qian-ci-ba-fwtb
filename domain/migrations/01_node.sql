CREATE TABLE IF NOT EXISTS demo_manifest (
    fixture TEXT PRIMARY KEY,
    installed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE nodes (
    node TEXT PRIMARY KEY,
    branch TEXT NOT NULL,
    res_h INTEGER NOT NULL CHECK(res_h>0),
    res_w INTEGER NOT NULL CHECK(res_w>0),
    heartbeat INTEGER NOT NULL CHECK(heartbeat>=0),
    epoch INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'available' CHECK(state IN ('available','suspended'))
);
