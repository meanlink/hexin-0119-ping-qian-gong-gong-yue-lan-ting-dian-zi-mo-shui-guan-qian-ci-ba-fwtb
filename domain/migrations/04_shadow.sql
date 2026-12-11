CREATE TABLE shadow_runs (
    probe TEXT PRIMARY KEY,
    node TEXT NOT NULL REFERENCES nodes(node),
    query_term TEXT NOT NULL,
    language TEXT NOT NULL,
    target TEXT NOT NULL REFERENCES labels(label),
    variant TEXT NOT NULL REFERENCES fragments(fragment),
    verdict TEXT NOT NULL DEFAULT 'unscored' CHECK(verdict IN ('hit','wrong','empty','unscored')),
    actual TEXT REFERENCES labels(label),
    node_epoch INTEGER NOT NULL DEFAULT 1,
    term_version INTEGER NOT NULL DEFAULT 1,
    label_version INTEGER NOT NULL DEFAULT 1,
    UNIQUE(node,query_term,language,variant)
);
