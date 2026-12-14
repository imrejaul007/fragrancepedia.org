"""CI-only fixtures, never deployed or published in production."""
import base64,json,os,subprocess,urllib.request,urllib.error
BASE="http://127.0.0.1:18372"
def call(path,expected=200,data=None,headers=None):
    req=urllib.request.Request(BASE+path,data=data,headers=headers or {})
    try:
        with urllib.request.urlopen(req,timeout=15) as r:
            assert r.status==expected,(path,r.status,expected)
            return r.read().decode()
    except urllib.error.HTTPError as e:
        assert e.code==expected,(path,e.code,expected)
        return e.read().decode()
def cli(*args):
    subprocess.run(["docker","compose","run","--rm","-T","migrate",*args],check=True)
# Test-only records in the ephemeral CI database. Source is intentionally example.org.
cli("python","-c", "from record_ops import clean_record,save_rows; save_rows([clean_record(dict(slug='ci-only-supplier',kind='suppliers',title='CI Test Supplier',summary='Ephemeral test record',source_url='https://example.org',source_title='CI fixture',country_code='AE',public_data={'applications':'candles','export_markets':'DE'})),clean_record(dict(slug='ci-only-buyer',kind='buyers',title='CI Test Buyer',summary='Ephemeral test record',source_url='https://example.org',source_title='CI fixture',country_code='DE'))],'ci-editor')")
assert not json.loads(call("/api/v1/records"))["records"]
call("/suppliers/ci-only-supplier",404)
cli("python","manage.py","publish","ci-only-supplier","--actor","ci-reviewer","--confirm-reviewed")
assert json.loads(call("/api/v1/record/suppliers/ci-only-supplier"))["slug"]=="ci-only-supplier"
assert json.loads(call("/api/v1/match?application=candles&country=DE"))["matches"][0]["slug"]=="ci-only-supplier"
assert "ci-only-supplier" in call("/sitemaps/records-0.xml")
r=subprocess.run(["docker","compose","run","--rm","-T","migrate","python","manage.py","publish","ci-only-buyer","--actor","ci-reviewer","--confirm-reviewed"])
assert r.returncode!=0,"Buyer consent gate failed"
assert not json.loads(call("/api/v1/buyers"))["buyers"]
cli("python","manage.py","withdraw","ci-only-supplier","--actor","ci-reviewer")
call("/suppliers/ci-only-supplier",404)
assert not json.loads(call("/api/v1/records"))["records"]
print("Editorial lifecycle, private drafts, matching and buyer consent checks passed")
