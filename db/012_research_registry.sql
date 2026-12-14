CREATE TABLE IF NOT EXISTS research_protocols (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 slug text UNIQUE NOT NULL CHECK(slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
 title text NOT NULL, question text NOT NULL, method text NOT NULL, endpoints text NOT NULL,
 limitations text NOT NULL, funding_disclosure text NOT NULL, public_authors text NOT NULL,
 operator text NOT NULL, rights_note text NOT NULL,
 state text NOT NULL DEFAULT 'draft' CHECK(state IN ('draft','registered','results-reviewed','withdrawn')),
 created_at timestamptz NOT NULL DEFAULT now(), protocol_reviewed_at timestamptz, protocol_reviewer text,
 result_summary text, result_limitations text, result_reviewer text, result_reviewed_at timestamptz,
 result_evidence_reference text,
 CHECK(state NOT IN ('registered','results-reviewed') OR (protocol_reviewed_at IS NOT NULL AND protocol_reviewer IS NOT NULL AND lower(trim(protocol_reviewer))<>lower(trim(operator)))),
 CHECK(state<>'results-reviewed' OR (result_summary IS NOT NULL AND result_limitations IS NOT NULL AND result_reviewer IS NOT NULL AND result_reviewed_at IS NOT NULL AND result_evidence_reference IS NOT NULL AND lower(trim(result_reviewer))<>lower(trim(operator))))
);
CREATE TABLE IF NOT EXISTS research_samples (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, protocol_id bigint NOT NULL REFERENCES research_protocols(id),
 sample_code text NOT NULL, material_reference text NOT NULL, batch_reference text NOT NULL,
 condition_note text NOT NULL, recorded_by text NOT NULL, created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(protocol_id,sample_code)
);
CREATE TABLE IF NOT EXISTS research_observations (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, sample_id bigint NOT NULL REFERENCES research_samples(id),
 endpoint text NOT NULL, observed_value text NOT NULL, unit text NOT NULL, method_note text NOT NULL,
 observed_at timestamptz NOT NULL, evidence_reference text NOT NULL, recorded_by text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS research_registry_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, protocol_id bigint NOT NULL REFERENCES research_protocols(id),
 actor text NOT NULL, action text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
CREATE OR REPLACE VIEW public_research_protocols AS
 SELECT slug,title,question,method,endpoints,limitations,funding_disclosure,public_authors,state,protocol_reviewed_at,
 CASE WHEN state='results-reviewed' THEN result_summary ELSE NULL END AS result_summary,
 CASE WHEN state='results-reviewed' THEN result_limitations ELSE NULL END AS result_limitations,
 CASE WHEN state='results-reviewed' THEN result_reviewed_at ELSE NULL END AS result_reviewed_at
 FROM research_protocols WHERE state IN ('registered','results-reviewed');
