CREATE TABLE IF NOT EXISTS data_import_batches (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, provider text NOT NULL CHECK(provider IN ('pubchem','un-comtrade')),
 source_url text NOT NULL CHECK(source_url ~ '^https://'), payload jsonb NOT NULL, payload_sha256 text NOT NULL,
 retrieved_at timestamptz NOT NULL DEFAULT now(), operator text NOT NULL, terms_note text NOT NULL,
 UNIQUE(provider,payload_sha256)
);
CREATE TABLE IF NOT EXISTS trade_indicators (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, batch_id bigint NOT NULL REFERENCES data_import_batches(id),
 reporter_code integer NOT NULL, reporter_iso text NOT NULL, year integer NOT NULL CHECK(year BETWEEN 1990 AND 2100),
 classification text NOT NULL, commodity_code text NOT NULL CHECK(commodity_code='330290'),
 flow text NOT NULL CHECK(flow IN ('M','X')), value_usd numeric NOT NULL CHECK(value_usd>=0), net_weight_kg numeric,
 is_reported boolean, is_aggregate boolean, reviewer text NOT NULL, reviewed_at timestamptz NOT NULL DEFAULT now(),
 methodology text NOT NULL, rights_note text NOT NULL, withdrawn_at timestamptz,
 UNIQUE(batch_id,reporter_code,year,flow,classification)
);
CREATE TABLE IF NOT EXISTS private_evidence (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, record_id bigint REFERENCES records(id),
 title text NOT NULL, mime_type text NOT NULL, content bytea NOT NULL CHECK(octet_length(content)<=10000000),
 sha256 text NOT NULL, operator text NOT NULL, rights_note text NOT NULL,
 retained_until date NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS evidence_access_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, evidence_id bigint NOT NULL,
 actor text NOT NULL, action text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE VIEW public_trade_indicators AS SELECT t.id,t.reporter_code,t.reporter_iso,t.year,t.classification,t.commodity_code,t.flow,t.value_usd,t.net_weight_kg,t.is_reported,t.is_aggregate,t.reviewer,t.reviewed_at,t.methodology,t.rights_note,b.source_url,b.retrieved_at FROM trade_indicators t JOIN data_import_batches b ON b.id=t.batch_id WHERE t.withdrawn_at IS NULL;
