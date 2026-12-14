CREATE TABLE IF NOT EXISTS translations (
 record_id bigint NOT NULL REFERENCES records(id),
 locale text NOT NULL CHECK(locale IN ('ar','fr','de','es','pt','it','pl','ru','hi','zh','ja','tr','id','ur','bn','sw','ha')),
 title text NOT NULL,summary text NOT NULL,body text NOT NULL,
 base_updated_at timestamptz NOT NULL,
 status text NOT NULL DEFAULT 'draft' CHECK(status IN ('draft','published','withdrawn')),
 translator text NOT NULL,reviewer text,reviewed_at timestamptz,
 updated_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY(record_id,locale),
 CHECK(status<>'published' OR (reviewer IS NOT NULL AND reviewed_at IS NOT NULL AND lower(trim(translator))<>lower(trim(reviewer))))
);
CREATE INDEX IF NOT EXISTS translated_public ON translations(locale,record_id) WHERE status='published';
CREATE TABLE IF NOT EXISTS translation_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,record_id bigint NOT NULL REFERENCES records(id),
 locale text NOT NULL,actor text NOT NULL,action text NOT NULL, snapshot jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now()
);
