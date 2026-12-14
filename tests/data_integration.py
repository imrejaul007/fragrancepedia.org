import subprocess
code="""
from server import db
from data_sources import snapshot,approve,public_trade
import os
r=dict(cmdCode='330290',partnerCode=0,flowCode='M',freqCode='A',reporterISO='ARE',classificationCode='H6',primaryValue=1000,netWgt=100,reporterCode=784,refYear=2024,isReported=True,isAggregate=False)
batch=snapshot('un-comtrade','https://example.org/ci-only',{'data':[r]},'ci-operator','CI only')
assert not public_trade()
try:approve(batch,'ci-operator','CI method','CI rights');raise AssertionError('self approval')
except ValueError:pass
approve(batch,'ci-reviewer','CI method','CI rights')
assert public_trade()[0]['value_usd']==1000
with db() as c:
    for table in ['data_import_batches','private_evidence','evidence_access_events']:
        assert not c.execute("SELECT has_table_privilege('fp_runtime',%s,'SELECT') AS ok",(table,)).fetchone()['ok']
print('Trade approval and private evidence access checks passed')
"""
subprocess.run(["docker","compose","run","--rm","-T","migrate","python","-c",code],check=True)
