CREATE TABLE IF NOT EXISTS records (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 slug text UNIQUE NOT NULL CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
 kind text NOT NULL CHECK (kind IN ('encyclopedia','suppliers','buyers','manufacturers','brands','ingredients','chemicals','applications','research','documentation','regulations','testing','reviews','rankings','market-intelligence','price-index','countries','trade','academy','news','datasets')),
 title text NOT NULL CHECK (length(title) BETWEEN 1 AND 240),
 summary text NOT NULL, body text NOT NULL DEFAULT '',
 country_code text CHECK (country_code ~ '^[A-Z]{2}$'),
 attributes jsonb NOT NULL DEFAULT '{}',
 source_url text NOT NULL CHECK (source_url ~ '^https://'),
 source_title text NOT NULL,
 evidence_status text NOT NULL DEFAULT 'unverified' CHECK (evidence_status IN ('unverified','source-reviewed','issuer-confirmed','independent-tested')),
 status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','published','withdrawn')),
 reviewer text, reviewed_at timestamptz,
 public_consent boolean NOT NULL DEFAULT false,
 created_at timestamptz NOT NULL DEFAULT now(),
 updated_at timestamptz NOT NULL DEFAULT now(),
 CHECK (status <> 'published' OR (reviewer IS NOT NULL AND length(trim(reviewer)) > 0 AND reviewed_at IS NOT NULL AND evidence_status <> 'unverified')),
 CHECK (kind <> 'buyers' OR status <> 'published' OR public_consent)
);
CREATE INDEX IF NOT EXISTS records_public_kind ON records(kind,country_code,title) WHERE status='published';
CREATE INDEX IF NOT EXISTS records_search ON records USING gin(to_tsvector('simple', title || ' ' || summary || ' ' || body)) WHERE status='published';
CREATE TABLE IF NOT EXISTS record_sources (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 record_id bigint NOT NULL REFERENCES records(id),
 url text NOT NULL CHECK (url ~ '^https://'), title text NOT NULL,
 publisher text, license text, accessed_at timestamptz NOT NULL DEFAULT now(), claim text NOT NULL
);
CREATE TABLE IF NOT EXISTS record_relations (
 source_id bigint NOT NULL REFERENCES records(id), target_id bigint NOT NULL REFERENCES records(id),
 relation text NOT NULL, evidence_id bigint REFERENCES record_sources(id),
 PRIMARY KEY(source_id,target_id,relation), CHECK(source_id <> target_id)
);
CREATE TABLE IF NOT EXISTS revisions (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, record_id bigint NOT NULL REFERENCES records(id),
 actor text NOT NULL, action text NOT NULL, snapshot jsonb NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS documents (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, record_id bigint NOT NULL REFERENCES records(id),
 document_type text NOT NULL, issuer text NOT NULL, batch_reference text, source_url text,
 verification text NOT NULL DEFAULT 'unverified' CHECK (verification IN ('unverified','issuer-confirmed','independent-reviewed','superseded')),
 issued_at date, expires_at date
);
CREATE TABLE IF NOT EXISTS sourcing_requests (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, buyer_id bigint REFERENCES records(id),
 application text NOT NULL, quantity_description text NOT NULL, destination_country text,
 status text NOT NULL DEFAULT 'private' CHECK(status IN ('private','approved','closed')),
 created_at timestamptz NOT NULL DEFAULT now()
);
