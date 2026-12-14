ALTER TABLE records ADD COLUMN IF NOT EXISTS first_published_at timestamptz;
UPDATE records SET first_published_at=reviewed_at WHERE status='published' AND first_published_at IS NULL;
CREATE TABLE IF NOT EXISTS discovery_queue (
 path text PRIMARY KEY CHECK(path ~ '^/[a-z0-9/-]+$'),
 changed_at timestamptz NOT NULL DEFAULT now(),
 submitted_at timestamptz,
 attempts integer NOT NULL DEFAULT 0
);
CREATE OR REPLACE FUNCTION fp_queue_discovery() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.status='published' OR (TG_OP='UPDATE' AND OLD.status='published') THEN
  INSERT INTO discovery_queue(path,changed_at,submitted_at,attempts)
  VALUES ('/'||NEW.kind||'/'||NEW.slug,now(),NULL,0)
  ON CONFLICT(path) DO UPDATE SET changed_at=excluded.changed_at,submitted_at=NULL,attempts=0;
 END IF;
 RETURN NEW;
END $$;
DROP TRIGGER IF EXISTS fp_record_discovery ON records;
CREATE TRIGGER fp_record_discovery AFTER INSERT OR UPDATE ON records FOR EACH ROW EXECUTE FUNCTION fp_queue_discovery();
