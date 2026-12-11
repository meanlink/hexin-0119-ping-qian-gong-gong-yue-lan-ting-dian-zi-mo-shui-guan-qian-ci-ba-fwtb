CREATE TABLE fragments (
    fragment TEXT PRIMARY KEY,
    label TEXT NOT NULL REFERENCES labels(label),
    term TEXT NOT NULL,
    language TEXT NOT NULL CHECK(language IN ('en','es','fr')),
    priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 10),
    version INTEGER NOT NULL DEFAULT 1,
    state TEXT NOT NULL DEFAULT 'draft' CHECK(state IN ('draft','approved','retired')),
    UNIQUE(label,term,language)
);
