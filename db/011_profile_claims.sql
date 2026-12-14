CREATE TABLE IF NOT EXISTS profile_claims (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 record_id bigint NOT NULL REFERENCES records(id),
 contact_name text NOT NULL CHECK(length(contact_name) BETWEEN 1 AND 150),
 business_email text NOT NULL CHECK(length(business_email) BETWEEN 3 AND 254),
 authorization_statement text NOT NULL CHECK(length(authorization_statement) BETWEEN 10 AND 2000),
 consent boolean NOT NULL CHECK(consent),
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','verified','rejected','revoked')),
 created_at timestamptz NOT NULL DEFAULT now(),
 reviewer text, reviewed_at timestamptz, evidence_reference text,
 CHECK(state='pending' OR (reviewer IS NOT NULL AND reviewed_at IS NOT NULL AND length(trim(evidence_reference))>0))
);
CREATE INDEX IF NOT EXISTS profile_claim_review ON profile_claims(state,id);
CREATE TABLE IF NOT EXISTS profile_suggestions (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 record_id bigint NOT NULL REFERENCES records(id),
 partner_username text NOT NULL REFERENCES partner_accounts(username),
 proposed_text text NOT NULL CHECK(length(proposed_text) BETWEEN 10 AND 4000),
 source_url text NOT NULL CHECK(source_url ~ '^https://'),
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','reviewed','rejected')),
 created_at timestamptz NOT NULL DEFAULT now(),
 reviewer text, reviewed_at timestamptz, decision_note text,
 CHECK(state='pending' OR (reviewer IS NOT NULL AND reviewed_at IS NOT NULL AND length(trim(decision_note))>0))
);
CREATE INDEX IF NOT EXISTS profile_suggestion_review ON profile_suggestions(state,id);
CREATE TABLE IF NOT EXISTS profile_claim_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 claim_id bigint REFERENCES profile_claims(id), suggestion_id bigint REFERENCES profile_suggestions(id),
 actor text NOT NULL, action text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 CHECK((claim_id IS NOT NULL) <> (suggestion_id IS NOT NULL))
);
