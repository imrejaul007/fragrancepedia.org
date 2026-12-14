CREATE TABLE IF NOT EXISTS partner_notifications (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, event_id bigint NOT NULL REFERENCES trade_events(id),
 username text NOT NULL REFERENCES partner_accounts(username), rfq_id bigint NOT NULL REFERENCES trade_rfqs(id),
 kind text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(), read_at timestamptz,
 UNIQUE(event_id,username)
);
CREATE INDEX IF NOT EXISTS partner_unread ON partner_notifications(username,id) WHERE read_at IS NULL;
