CREATE TABLE IF NOT EXISTS customer_experiences (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 supplier_id bigint NOT NULL REFERENCES records(id),
 inbox_id bigint UNIQUE NOT NULL REFERENCES inbox(id),
 public_alias text NOT NULL, application text NOT NULL, experience text NOT NULL,
 rating integer NOT NULL CHECK(rating BETWEEN 1 AND 5),
 verification text NOT NULL CHECK(verification IN ('customer-confirmed','purchase-evidence-reviewed')),
 private_evidence_reference text NOT NULL, consent boolean NOT NULL CHECK(consent),
 conflict_disclosure text NOT NULL, moderator text NOT NULL, second_reviewer text NOT NULL,
 reviewed_at timestamptz NOT NULL DEFAULT now(), withdrawn_at timestamptz,
 CHECK (lower(trim(moderator))<>lower(trim(second_reviewer)))
);
CREATE TABLE IF NOT EXISTS supplier_assessments (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 supplier_id bigint NOT NULL REFERENCES records(id), comparison_group text NOT NULL,
 methodology_version text NOT NULL, criteria jsonb NOT NULL, evidence jsonb NOT NULL,
 conflict_disclosure text NOT NULL, evaluator text NOT NULL, second_reviewer text NOT NULL,
 reviewed_at timestamptz NOT NULL DEFAULT now(), withdrawn_at timestamptz,
 CHECK (lower(trim(evaluator))<>lower(trim(second_reviewer)))
);
CREATE UNIQUE INDEX IF NOT EXISTS active_assessment ON supplier_assessments(supplier_id,comparison_group,methodology_version) WHERE withdrawn_at IS NULL;
