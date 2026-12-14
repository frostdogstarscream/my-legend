CREATE TABLE IF NOT EXISTS interactive_series (
    id text PRIMARY KEY,
    owner_id text NOT NULL,
    work_id text NOT NULL,
    title text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS interactive_episodes (
    id text PRIMARY KEY,
    series_id text NOT NULL REFERENCES interactive_series(id) ON DELETE CASCADE,
    flow_id text NOT NULL,
    episode_no int NOT NULL,
    title text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (series_id, episode_no),
    UNIQUE (flow_id)
);
CREATE TABLE IF NOT EXISTS interactive_choices (
    id text PRIMARY KEY,
    episode_id text NOT NULL REFERENCES interactive_episodes(id) ON DELETE CASCADE,
    at_frame int NOT NULL,
    prompt text NOT NULL,
    sort_order int NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS interactive_branches (
    id text PRIMARY KEY,
    choice_id text NOT NULL REFERENCES interactive_choices(id) ON DELETE CASCADE,
    label text NOT NULL,
    target_flow_id text,
    target_frame int,
    ending boolean NOT NULL DEFAULT false,
    sort_order int NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS interactive_traits (
    id text PRIMARY KEY,
    series_id text NOT NULL REFERENCES interactive_series(id) ON DELETE CASCADE,
    character_id text NOT NULL,
    name text NOT NULL,
    power int NOT NULL DEFAULT 0,
    tags jsonb NOT NULL DEFAULT '[]'::jsonb,
    UNIQUE (series_id, character_id)
);
CREATE INDEX IF NOT EXISTS interactive_episodes_flow ON interactive_episodes(flow_id);
CREATE INDEX IF NOT EXISTS interactive_choices_episode ON interactive_choices(episode_id, at_frame);
CREATE INDEX IF NOT EXISTS interactive_branches_choice ON interactive_branches(choice_id, sort_order);
INSERT INTO schema_versions(version) VALUES(8) ON CONFLICT DO NOTHING;
