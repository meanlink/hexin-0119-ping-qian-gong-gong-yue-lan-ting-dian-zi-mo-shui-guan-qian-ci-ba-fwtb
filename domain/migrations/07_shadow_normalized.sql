-- 现场回放按归一化问法（大小写不敏感）计数：同一句 magnified 的 512 种
-- 大小写各是一份独立回放，但在核验单里只算一种问法。
ALTER TABLE shadow_runs ADD COLUMN query_key TEXT NOT NULL DEFAULT '';
UPDATE shadow_runs SET query_key = lower(query_term) WHERE query_key = '';

CREATE TABLE shadow_runs_v2 (
    probe TEXT PRIMARY KEY,
    node TEXT NOT NULL REFERENCES nodes(node),
    query_term TEXT NOT NULL,
    query_key TEXT NOT NULL,
    language TEXT NOT NULL,
    target TEXT NOT NULL REFERENCES labels(label),
    variant TEXT NOT NULL REFERENCES fragments(fragment),
    verdict TEXT NOT NULL DEFAULT 'unscored' CHECK(verdict IN ('hit','wrong','empty','unscored')),
    actual TEXT REFERENCES labels(label),
    node_epoch INTEGER NOT NULL DEFAULT 1,
    term_version INTEGER NOT NULL DEFAULT 1,
    label_version INTEGER NOT NULL DEFAULT 1,
    -- 原始拼写（含大小写）完全相同才判重；归一化问法允许一份份不同回放。
    UNIQUE(node, query_term, language, variant)
);

INSERT INTO shadow_runs_v2
    (probe, node, query_term, query_key, language, target, variant, verdict,
     actual, node_epoch, term_version, label_version)
SELECT probe, node, query_term, query_key, language, target, variant, verdict,
       actual, node_epoch, term_version, label_version
FROM shadow_runs;

DROP TABLE shadow_runs;
ALTER TABLE shadow_runs_v2 RENAME TO shadow_runs;

CREATE INDEX IF NOT EXISTS idx_shadow_gate ON shadow_runs (
    node, variant, node_epoch, term_version, label_version
);
