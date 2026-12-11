CREATE TABLE releases (
    release TEXT PRIMARY KEY,
    node TEXT NOT NULL REFERENCES nodes(node),
    fragment TEXT NOT NULL REFERENCES fragments(fragment),
    epoch INTEGER NOT NULL,
    label_version INTEGER NOT NULL,
    fragment_version INTEGER NOT NULL,
    state TEXT NOT NULL DEFAULT 'serving' CHECK(state IN ('serving','stale')),
    issued_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(node,fragment,epoch,label_version,fragment_version)
);
