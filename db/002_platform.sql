ALTER TABLE records ADD COLUMN IF NOT EXISTS public_data jsonb NOT NULL DEFAULT '{}';
CREATE TABLE IF NOT EXISTS inbox (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 type text NOT NULL CHECK (type IN ('supplier','buyer','rfq','correction','review','research','document')),
 name text NOT NULL, email text NOT NULL, country_code text, application text,
 message text NOT NULL, consent boolean NOT NULL CHECK (consent),
 status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','reviewing','closed')),
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS moderation_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, inbox_id bigint REFERENCES inbox(id),
 actor text NOT NULL, action text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS market_observations (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 country_code text NOT NULL CHECK(country_code ~ '^[A-Z]{2}$'),
 application text NOT NULL, price_usd_per_kg numeric NOT NULL CHECK(price_usd_per_kg > 0),
 observed_on date NOT NULL, source_url text NOT NULL CHECK(source_url ~ '^https://'),
 source_title text NOT NULL, source_organization text NOT NULL, terms text NOT NULL,
 reviewed_by text, reviewed_at timestamptz, public_permission boolean NOT NULL DEFAULT false,
 CHECK((reviewed_by IS NULL) = (reviewed_at IS NULL))
);
CREATE INDEX IF NOT EXISTS inbox_pending ON inbox(status,created_at);
CREATE INDEX IF NOT EXISTS market_group ON market_observations(country_code,application,observed_on);
