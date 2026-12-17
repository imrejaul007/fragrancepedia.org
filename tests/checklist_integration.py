"""Run with the disposable CI database only."""
import os
from scripts.import_starter_drafts import run
from scripts.stage_checklist import stage, validate
from record_ops import transition, edit_draft
from server import db

if os.getenv("FP_DISPOSABLE_CI") != "1" or os.getenv("PGHOST") != "db":
    raise SystemExit("Requires disposable CI database")

slug = validate()["source"]["slug"]
with db() as conn:
    assert not conn.execute("SELECT 1 FROM records WHERE slug=%s", (slug,)).fetchone()
assert run("CI editor")["published"] == 0
assert run("CI editor")["drafts_imported"] == 0
with db() as conn:
    assert conn.execute("SELECT count(*) AS n FROM records WHERE kind='suppliers' AND status='draft'").fetchone()["n"] >= 13
try:
    stage("CI editor")
except ValueError as exc:
    assert "published English source" in str(exc)
else:
    raise AssertionError("Draft source was accepted")
edit_draft(validate()["source"],"CI editor")
transition(slug,"CI reviewer","publish")
# Even a live source must still match what the translator saw.
from unittest.mock import patch
pack = validate()
pack["source"]["body"] += " Superseded version."
with patch("scripts.stage_checklist.validate", return_value=pack):
    try:
        stage("CI translator")
    except ValueError as exc:
        assert "matching published English source" in str(exc)
    else:
        raise AssertionError("Mismatched published source was accepted")
assert stage("CI translator") == {"staged":17,"skipped":0,"published":0}
assert stage("CI second operator") == {"staged":0,"skipped":17,"published":0}
with db() as conn:
    assert conn.execute("""SELECT count(*) AS n FROM translations t JOIN records r ON t.record_id=r.id
        WHERE r.slug=%s AND t.status='draft' AND t.translator='CI translator'""", (slug,)).fetchone()["n"] == 17
print("Supplier intake and 17 non-overwriting translation drafts passed")
