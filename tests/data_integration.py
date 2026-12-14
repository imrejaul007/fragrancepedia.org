import subprocess
code="""
from server import db
from data_sources import snapshot,approve,public_trade
import os
r=dict(cmdCode='330290',partnerCode=0,flowCode='M',freqCode='A',reporterISO='ARE',classificationCode='H6',primaryValue=1000,netWgt=100,reporterCode=784,refYear=2024,isReported=True,isAggregate=False)
batch=snapshot('un-comtrade','https://example.org/ci-only',{'data':[r]},'ci-operator','CI only')
from trade_compare import compare
from trade_review import run
from trade_pilot import SCOPE,query
args = dict(reporter="ARE",year="2025",flow="M",classification="H6")
pilot = dict(scope=SCOPE, year=2025, flow="M", labels=["ARE"],
    reference=[dict(reporterCodeIsoAlpha3="ARE",reporterCode=784,isGroup=False)],
    response=dict(count=1,data=[dict(r,refYear=2025,period="2025",isOriginalClassification=True,
        typeCode="C",partner2Code=0,motCode=0,mosCode="0",customsCode="C00",primaryValue=1250)]))
later=snapshot("un-comtrade",query(2025,"M",["784"]),pilot,"ci-operator","CI only")
assert run(year=2025,reporter="ARE",flow="M")["eligibility"] == {"pending_review":1}
assert not public_trade() and not compare(args)["observations"]
try:approve(batch,'ci-operator','CI method','CI rights');raise AssertionError('self approval')
except ValueError:pass
approve(batch,'ci-reviewer','CI method','CI rights')
assert public_trade()[0]['value_usd']==1000
assert compare(args)["status"] == "missing_observation"
approve(later,'ci-reviewer','CI method','CI rights')
assert compare(args)["change_percent"] == "25.00"
with db() as c:
    c.execute("UPDATE trade_indicators SET withdrawn_at=now() WHERE batch_id=%s",(later,))
assert compare(args)["status"] == "missing_observation"
with db() as c:
    for table in ['data_import_batches','private_evidence','evidence_access_events']:
        assert not c.execute("SELECT has_table_privilege('fp_runtime',%s,'SELECT') AS ok",(table,)).fetchone()['ok']
print('Trade approval and private evidence access checks passed')
"""
subprocess.run(["docker","compose","run","--rm","-T","migrate","python","-c",code],check=True)

# Exercise the real app role as well as the privileged, disposable CI database.
# The 2025 example is withdrawn, so neither interface may return a comparison.
import json
from urllib.request import Request, urlopen

base = "http://127.0.0.1:18372"
params = "?reporter=ARE&year=2025&flow=M&classification=H6"
with urlopen(base + "/api/v1/trade-statistics/compare" + params, timeout=10) as response:
    comparison = json.load(response)
assert comparison["status"] == "missing_observation"
assert [r["year"] for r in comparison["observations"]] == [2024]
with urlopen(base + "/trade-statistics/compare" + params, timeout=10) as response:
    page = response.read().decode()
assert "No reviewed observation" in page and "noindex" in page
request = Request(base + "/api/mcp", data=json.dumps(dict(
    jsonrpc="2.0", id=3, method="tools/call",
    params=dict(name="compare_trade_years", arguments=comparison["filters"])
)).encode(), headers={"Content-Type":"application/json"})
with urlopen(request, timeout=10) as response:
    payload = json.load(response)
assert json.loads(payload["result"]["content"][0]["text"])["data"] == comparison
print("Comparison withdrawal verified over HTML, REST and MCP")
