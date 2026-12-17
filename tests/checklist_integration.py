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
from scripts.review_status import status
with db() as conn:
    assert status(conn)=={"matching_translations":17,"matching_technical":7}
print("Supplier intake and 17 non-overwriting translation drafts passed")

from scripts.business_release import release, entries
with db() as conn:
    def buyer_rows():
        return conn.execute("SELECT * FROM records WHERE kind='buyers' ORDER BY id").fetchall()
    buyers_before = buyer_rows()
    preview = release(conn)
    assert len(preview["eligible"]) == 18 and not preview["held"] and not preview["published"]
    before = next(entries())[0]
    conn.execute("UPDATE records SET summary='CI manual edit' WHERE slug=%s", (before["slug"],))
    assert release(conn)["held"] == [before["slug"]]
    try:
        with conn.transaction():
            release(conn, True)
    except ValueError as error:
        assert "Release cancelled" in str(error)
    else:
        raise AssertionError("A partial publication was allowed")
    assert len(release(conn)["eligible"]) == 17
    conn.execute("UPDATE records SET summary=%s WHERE slug=%s", (before["summary"],before["slug"]))
    assert len(release(conn, True)["published"]) == 18
    assert len(release(conn, True)["unchanged"]) == 18
    assert conn.execute("""SELECT count(DISTINCT r.id) AS n FROM record_sources s
        JOIN records r ON r.id=s.record_id WHERE r.status='published'
        AND r.kind IN ('suppliers','manufacturers')""").fetchone()["n"] >= 18
    assert buyer_rows() == buyers_before
print("Business release passed with manual edits protected and all sources attached")

from scripts.check_public_release import verify_directory
assert verify_directory("http://app:8080")["reviewed_profiles"] == 18
print("Directory API, sitemap, schema, buyer guide and profile evidence passed")

from scripts.check_public_release import fetch
search_page = fetch("http://app:8080","/search?q=fragrance+oil+suppliers+in+Canada")
assert 'href="/suppliers/voyageur-soap-and-candle-supply"' in search_page
assert 'href="/suppliers/voyageur-soap-and-candle-supply"' not in fetch("http://app:8080","/search?q=buyers+in+Canada")

# Exercise each translated article over HTTP, including its withdrawal.
# The database guard at the top of this module excludes production.
from localization import LABELS, RTL, publish, withdraw
import re
origin = "http://app:8080"
base = "/encyclopedia/"+slug
def translated_urls():
    index=fetch(origin,"/sitemap.xml")
    return "".join(fetch(origin,path) for path in re.findall(r"/sitemap-lang-[0-9]+[.]xml",index))
def missing(path):
    fetch(origin,path,404)
for lang in LABELS:
    missing("/lang/"+lang+base)
    publish(slug,lang,"Disposable CI fixture")
try:
    mapped=translated_urls()
    english=fetch(origin,base)
    for lang,labels in LABELS.items():
        path="/lang/"+lang+base
        assert path in mapped and path in english
        page=fetch(origin,path)
        assert labels["reviewer"] in page and labels["languages"] in page
        assert 'lang="'+lang+'" dir="'+("rtl" if lang in RTL else "ltr")+'"' in page
        assert "translationOfWork" in page and "index,follow" in page and 'hreflang="x-default"' in page
        assert all('hreflang="'+code+'"' in page for code in LABELS)
        assert path in fetch(origin,"/lang/"+lang)
finally:
    for lang in LABELS:
        withdraw(slug,lang,"Disposable CI fixture")
assert base not in translated_urls()
for lang in LABELS:
    missing("/lang/"+lang+base)
print("All 17 edition pages, alternates, language sitemaps and withdrawals passed")

assert "/suppliers/voyageur-soap-and-candle-supply" in fetch(origin,"/api/v1/answers?q=fragrance+oil+suppliers+in+Canada")
assert "/suppliers/" not in fetch(origin,"/api/v1/answers?q=fragrance+oil+buyers+in+Canada")
