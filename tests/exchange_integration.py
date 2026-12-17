"""Isolated CI database only: exercise access boundaries and quote selection."""
import subprocess
code="""
from datetime import date,timedelta
from record_ops import clean_record,save_rows,transition
from exchange import provision,act,rfq
from server import db
for slug,kind in [('trade-test-buyer','buyers'),('trade-test-supplier','suppliers'),('trade-test-other','suppliers')]:
    save_rows([clean_record(dict(slug=slug,kind=kind,title=slug,summary='CI only',source_url='https://example.org',source_title='Fixture'))],'ci')
    if kind=='buyers':
        import hashlib
        digest=hashlib.sha256(b'consent test fixture').hexdigest()
        try:
            transition(slug,'ci-reviewer','publish',True)
        except ValueError as exc:
            assert "consent" in str(exc)
        else:
            raise AssertionError('Unsupported checkbox approval')
        transition(slug,'ci-reviewer','publish',True,proof=digest,signed=date.today().isoformat())
        with db() as c:
            receipt=c.execute("SELECT v.snapshot FROM revisions v JOIN records r ON v.record_id=r.id WHERE r.slug=%s AND v.action='publish'",(slug,)).fetchone()
            assert receipt['snapshot']['buyer_consent_receipt']['sha256']==digest
    else:
        transition(slug,'ci-reviewer','publish')
    role='buyer' if kind=='buyers' else 'supplier'
    provision(slug,slug,role,'test-only-long-password')
with db() as c:
    acc={r['username']:r for r in c.execute("SELECT username,company_id,role FROM partner_accounts").fetchall()}
b=acc['trade-test-buyer'];s=acc['trade-test-supplier'];o=acc['trade-test-other']
d=(date.today()+timedelta(days=7)).isoformat()
id=act(b,'create',dict(title='CI RFQ',application='candles',specification='CI test',quantity_kg='12',destination_country='AE',deadline=d))
act(b,'invite',dict(rfq_id=id,supplier_slug='trade-test-supplier'))
with db() as c:
    assert rfq(c,o,id) is None
    assert c.execute("SELECT count(*) AS n FROM partner_notifications WHERE username=%s",(s['username'],)).fetchone()['n']==1
    assert c.execute("SELECT count(*) AS n FROM partner_notifications WHERE username=%s",(o['username'],)).fetchone()['n']==0
try:act(o,'quote',dict(rfq_id=id));raise AssertionError('unauthorized quote')
except PermissionError:pass
act(s,'quote',dict(rfq_id=id,currency='USD',price_per_kg='20',shipping_cost='5',terms='CI terms',validity=d))
act(s,'quote',dict(rfq_id=id,currency='USD',price_per_kg='18',shipping_cost='5',terms='CI revised',validity=d))
act(s,'message',dict(rfq_id=id,body='CI message'))
with db() as c: quote=c.execute("SELECT id FROM trade_quotes WHERE rfq_id=%s AND state='offered'",(id,)).fetchone()['id']
act(b,'select',dict(rfq_id=id,quote_id=quote,confirm='yes'))
with db() as c: assert rfq(c,b,id)['state']=='selected'
act(b,'close',dict(rfq_id=id))
with db() as c: assert rfq(c,b,id)['state']=='closed'
print('Exchange authorization and quotation lifecycle passed')
"""
subprocess.run(["docker","compose","run","--rm","-T","migrate","python","-c",code],check=True)
