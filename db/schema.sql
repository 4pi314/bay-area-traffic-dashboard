-- Migration 1: execute with the migration/owner role, never the API reader.
CREATE TABLE IF NOT EXISTS schema_version (version integer PRIMARY KEY);
CREATE TABLE IF NOT EXISTS snapshots (
    id text PRIMARY KEY,
    mode text NOT NULL CHECK (mode IN ('demo', 'live')),
    source text NOT NULL,
    fetched_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE IF NOT EXISTS incidents (
    snapshot_id text NOT NULL REFERENCES snapshots(id) ON DELETE CASCADE,
    id text NOT NULL,
    source_event_id text NOT NULL,
    data jsonb NOT NULL,
    geometry jsonb,
    PRIMARY KEY (snapshot_id, id),
    UNIQUE (snapshot_id, source_event_id)
);
CREATE TABLE IF NOT EXISTS collection_state (
    singleton integer PRIMARY KEY CHECK (singleton = 1),
    active_snapshot_id text REFERENCES snapshots(id),
    last_outcome text NOT NULL DEFAULT 'never_collected',
    last_attempt_at timestamptz,
    next_request_at timestamptz
);
INSERT INTO collection_state(singleton) VALUES (1) ON CONFLICT DO NOTHING;
CREATE TABLE IF NOT EXISTS request_attempts (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    attempted_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX IF NOT EXISTS request_attempts_time_idx ON request_attempts(attempted_at);
INSERT INTO schema_version(version) VALUES (1) ON CONFLICT DO NOTHING;
