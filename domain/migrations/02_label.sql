CREATE TABLE labels (
    label TEXT PRIMARY KEY,
    node TEXT NOT NULL REFERENCES nodes(node),
    title TEXT NOT NULL,
    aisle TEXT NOT NULL,
    width INTEGER NOT NULL CHECK(width>0),
    version INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'readable' CHECK(state IN ('readable','archived')),
    UNIQUE(node,aisle)
);
