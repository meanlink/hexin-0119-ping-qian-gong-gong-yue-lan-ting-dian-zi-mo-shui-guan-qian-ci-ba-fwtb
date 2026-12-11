CREATE TABLE verification_orders (
    verification TEXT PRIMARY KEY,
    node TEXT NOT NULL REFERENCES nodes(node),
    target TEXT NOT NULL REFERENCES labels(label),
    fragment TEXT NOT NULL REFERENCES fragments(fragment),
    phrase_a TEXT NOT NULL,
    purpose_a TEXT NOT NULL,
    phrase_b TEXT NOT NULL,
    purpose_b TEXT NOT NULL,
    chosen TEXT NOT NULL CHECK(chosen IN ('a','b')),
    chosen_phrase TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'open' CHECK(state IN ('open','blocked','released')),
    block_reason TEXT,
    release TEXT REFERENCES releases(release),
    opened_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
