CREATE TABLE IF NOT EXISTS staff_accounts (
 username text PRIMARY KEY CHECK(username ~ '^[a-z0-9][a-z0-9_.-]{2,63}$'),
 display_name text NOT NULL, role text NOT NULL CHECK(role IN ('editor','reviewer','administrator')),
 password_hash text NOT NULL, active boolean NOT NULL DEFAULT true, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS staff_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, username text NOT NULL,
 action text NOT NULL, occurred_at timestamptz NOT NULL DEFAULT now()
);
