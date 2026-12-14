ALTER TABLE records DROP CONSTRAINT IF EXISTS records_kind_check;
ALTER TABLE records ADD CONSTRAINT records_kind_check CHECK (kind IN ('encyclopedia','suppliers','buyers','manufacturers','brands','ingredients','chemicals','applications','research','documentation','regulations','testing','reviews','rankings','market-intelligence','price-index','countries','trade','academy','news','datasets','fragrances','laboratories','equipment','packaging'));
CREATE INDEX IF NOT EXISTS records_catalogue_data ON records USING gin(public_data) WHERE status='published';
