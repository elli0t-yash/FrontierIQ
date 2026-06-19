-- Organisations (team container)
CREATE TABLE organisations (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name        TEXT NOT NULL,
  created_at  TIMESTAMPTZ DEFAULT now()
);

-- Organisation members (join table)
CREATE TABLE org_members (
  org_id   UUID REFERENCES organisations(id) ON DELETE CASCADE,
  user_id  UUID NOT NULL,
  role     TEXT NOT NULL DEFAULT 'member',
  PRIMARY KEY (org_id, user_id)
);

-- Workspaces (saved landscape runs)
CREATE TABLE workspaces (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     UUID NOT NULL,
  org_id      UUID REFERENCES organisations(id) ON DELETE SET NULL,
  topic       TEXT NOT NULL,
  result_json JSONB NOT NULL,
  is_shared   BOOLEAN DEFAULT false,
  created_at  TIMESTAMPTZ DEFAULT now(),
  updated_at  TIMESTAMPTZ DEFAULT now()
);

-- Annotations (comments on papers within a workspace)
CREATE TABLE annotations (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  workspace_id UUID REFERENCES workspaces(id) ON DELETE CASCADE,
  user_id      UUID NOT NULL,
  paper_title  TEXT NOT NULL,
  note         TEXT NOT NULL,
  created_at   TIMESTAMPTZ DEFAULT now()
);

-- Digest subscriptions
CREATE TABLE digest_subscriptions (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       UUID NOT NULL,
  email         TEXT NOT NULL,
  topic         TEXT NOT NULL,
  frequency     TEXT NOT NULL DEFAULT 'weekly',
  last_sent_at  TIMESTAMPTZ,
  last_snapshot JSONB,
  created_at    TIMESTAMPTZ DEFAULT now()
);

-- RLS policies
ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
CREATE POLICY "owner access" ON workspaces
  USING (user_id = auth.uid() OR is_shared = true);

ALTER TABLE annotations ENABLE ROW LEVEL SECURITY;
CREATE POLICY "workspace member access" ON annotations
  USING (workspace_id IN (
    SELECT id FROM workspaces
    WHERE user_id = auth.uid() OR is_shared = true
  ));
