ALTER TABLE records ADD COLUMN IF NOT EXISTS editorial_review_required boolean NOT NULL DEFAULT false;
