# Persistent state

SQLite uses WAL and foreign keys. Each successful command writes one runtime event inside the same transaction as its domain changes. The audit process appends a deterministic digest to its ordered event chain without storing request bodies.

The storage process creates a consistent SQLite backup and checks its integrity before atomically replacing `latest.snapshot`. Copy it outside the active volume before removing the volume. Restore to a separate database while the service is stopped, open the copy and run `PRAGMA integrity_check` before switching the configured path.

Schema initialization applies the root domain schema once. Ordered migration files are named by their intended application order and are applied under a write lock. Migration `07` rebuilds `shadow_runs` with the case-insensitive `query_key` column and the `idx_shadow_gate` covering index; migration `06` adds the `verification_orders` slip table. A release halted by a verification slip records its `blocked` state in a separate transaction after the publishing transaction rolls back, so the original slip keeps both the dispatched question and the blocking reason.
