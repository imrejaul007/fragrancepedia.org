"""Private business representation claims and proposed corrections.
Verification never confers automatic account access or alters a public listing.
"""
import hmac,re
from urllib.parse import urlsplit
from server import db,e,shell,SITE
ORG_KINDS=("suppliers","buyers","manufacturers","brands","laboratories","equipment","packaging")
def valid_text(value,minimum,maximum):
    value=str(value or "").strip()
    if not minimum<=len(value)<=maximum:raise ValueError("Invalid field length")
    return value
def https_source(value):
    value=valid_text(value,10,1000)
    u=urlsplit(value)
    if u.scheme!="https" or not u.hostname or u.username or u.password:raise ValueError("Public HTTPS source required")
    return value
def find_record(c,slug):
    return c.execute("SELECT id,slug,title,kind FROM records WHERE slug=%s AND status='published' AND kind=ANY(%s)",(slug,list(ORG_KINDS))).fetchone()
def submit_claim(c,r):
    slug=valid_text(r.get("slug"),1,160)
    target=find_record(c,slug)
    if not target:raise ValueError("Published business profile required")
    name=valid_text(r.get("contact_name"),1,150)
    email=valid_text(r.get("business_email"),3,254)
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email) or r.get("consent")!="yes" or r.get("website"):raise ValueError("Invalid request or consent")
    statement=valid_text(r.get("authorization_statement"),10,2000)
    row=c.execute("INSERT INTO profile_claims(record_id,contact_name,business_email,authorization_statement,consent) VALUES (%s,%s,%s,%s,true) RETURNING id",(target["id"],name,email,statement)).fetchone()
    c.execute("INSERT INTO profile_claim_events(claim_id,actor,action) VALUES (%s,'claimant','submitted')",(row["id"],))
    return row["id"]
def decide_claim(c,id,actor,state,evidence):
    evidence=valid_text(evidence,5,1000)
    if state not in ("verified","rejected","revoked"):raise ValueError("Invalid decision")
    row=c.execute("SELECT state FROM profile_claims WHERE id=%s FOR UPDATE",(id,)).fetchone()
    if not row or (row["state"],state) not in (("pending","verified"),("pending","rejected"),("verified","revoked")):raise ValueError("Invalid state transition")
    c.execute("UPDATE profile_claims SET state=%s,reviewer=%s,reviewed_at=now(),evidence_reference=%s WHERE id=%s",(state,actor,evidence,id))
    c.execute("INSERT INTO profile_claim_events(claim_id,actor,action) VALUES (%s,%s,%s)",(id,actor,state))
def submit_suggestion(c,a,r):
    proposed=valid_text(r.get("proposed_text"),10,4000)
    source=https_source(r.get("source_url"))
    # Bind to the authenticated partner account, never a user-supplied record ID.
    target=c.execute("SELECT p.company_id FROM partner_accounts p JOIN records r ON r.id=p.company_id WHERE p.username=%s AND p.active AND p.company_id=%s AND r.status='published'",(a["username"],a["company_id"])).fetchone()
    if not target:raise ValueError("Active partner profile required")
    row=c.execute("INSERT INTO profile_suggestions(record_id,partner_username,proposed_text,source_url) VALUES (%s,%s,%s,%s) RETURNING id",(target["company_id"],a["username"],proposed,source)).fetchone()
    c.execute("INSERT INTO profile_claim_events(suggestion_id,actor,action) VALUES (%s,%s,'submitted')",(row["id"],a["username"]))
    return row["id"]
def decide_suggestion(c,id,actor,state,note):
    if state not in ("reviewed","rejected"):raise ValueError("Invalid decision")
    note=valid_text(note,5,1000)
    row=c.execute("UPDATE profile_suggestions SET state=%s,reviewer=%s,reviewed_at=now(),decision_note=%s WHERE id=%s AND state='pending' RETURNING id",(state,actor,note,id)).fetchone()
    if not row:raise ValueError("Pending suggestion required")
    c.execute("INSERT INTO profile_claim_events(suggestion_id,actor,action) VALUES (%s,%s,%s)",(id,actor,state))
def get(h,p,args):
    if p not in ("/claim-profile","/exchange/profile","/admin/profile-claims"):return False
    from platform_ext import enabled,field,admin_ok,hidden
    if p=="/claim-profile":
        if not enabled():h.reply(404,"Profile claims are not enabled","text/plain");return True
        slug=args.get("slug",[""])[0][:160]
        body='<h1>Claim a business profile</h1><p>Request a private review of your authority to represent a listed company. No claim automatically changes public records or proves product quality. Do not send passwords, personal identity documents or confidential formulas here.</p>'
        if slug:
            with db() as c:r=find_record(c,slug)
            if not r:h.reply(404,"Business profile not found","text/plain");return True
            body+='<p>Company: '+e(r["title"])+'</p>'
        body+='<form method="post">'+field("slug",slug)+field("contact_name")+field("business_email")+field("authorization_statement",area=True)+'<label hidden>Website<input name="website" tabindex="-1" autocomplete="off"></label><label><input type="checkbox" name="consent" value="yes" required> I consent to private processing for verification and follow-up.</label><button>Request review</button></form>'
    elif p=="/exchange/profile":
        from exchange import auth,csrf
        a=auth(h)
        if not a:return True
        with db() as c:rows=c.execute("SELECT id,state,created_at FROM profile_suggestions WHERE partner_username=%s ORDER BY id DESC LIMIT 50",(a["username"],)).fetchall()
        body='<h1>Suggest changes to your business profile</h1><p>Changes are reviewed independently before publication.</p><form method="post"><input type="hidden" name="csrf" value="'+e(csrf(a))+'">'+field("proposed_text",area=True)+field("source_url")+'<button>Submit suggestion</button></form><h2>Previous suggestions</h2>'+''.join('<p>Request '+str(r["id"])+' · '+e(r["state"])+' · '+e(r["created_at"])+'</p>' for r in rows)
    else:
        if not admin_ok(h):return True
        if h.staff["role"] not in ("reviewer","administrator"):h.reply(403,"Reviewer access required","text/plain");return True
        with db() as c:
            claims=c.execute("SELECT p.*,r.title FROM profile_claims p JOIN records r ON r.id=p.record_id WHERE p.state IN ('pending','verified') ORDER BY p.id DESC LIMIT 100").fetchall()
            suggestions=c.execute("SELECT p.*,r.title FROM profile_suggestions p JOIN records r ON r.id=p.record_id WHERE p.state='pending' ORDER BY p.id DESC LIMIT 100").fetchall()
        body='<h1>Business representation and corrections</h1><p>Verify authorization through an independent official business channel. Store evidence securely; enter only a restricted internal evidence reference. Verification does not issue login credentials, publish changes, certify products or approve reviews.</p><h2>Claims</h2>'
        for r in claims:
            choices='<option value="verified">Verified</option><option value="rejected">Rejected</option>' if r["state"]=="pending" else '<option value="revoked">Revoke</option>'
            body+='<article class="tile"><h3>'+e(r["title"])+' · '+e(r["state"])+'</h3><p>'+e(r["contact_name"])+' · '+e(r["business_email"])+'</p><p>'+e(r["authorization_statement"])+'</p><form method="post">'+hidden(h)+'<input type="hidden" name="type" value="claim"><input type="hidden" name="id" value="'+str(r["id"])+'"><select name="state">'+choices+'</select>'+field("note",area=True)+'<button>Record decision</button></form></article>'
        body+='<h2>Partner suggestions</h2>'
        for r in suggestions:
            body+='<article class="tile"><h3>'+e(r["title"])+'</h3><p>'+e(r["proposed_text"])+'</p><p><a href="'+e(r["source_url"])+'">Source</a></p><form method="post">'+hidden(h)+'<input type="hidden" name="type" value="suggestion"><input type="hidden" name="id" value="'+str(r["id"])+'"><select name="state"><option value="reviewed">Reviewed</option><option value="rejected">Rejected</option></select>'+field("note",area=True)+'<button>Record decision</button></form></article>'
        body+='<p>Use the editorial record workflow separately for any approved changes.</p>'
    h.reply(200,shell("Business profile verification","Private business representation workflow",p,body,True));return True
def post(h):
    p=urlsplit(h.path).path.rstrip("/")
    if p not in ("/claim-profile","/exchange/profile","/admin/profile-claims"):return False
    from platform_ext import enabled,form,admin_ok,csrf as admin_csrf,actor
    if h.headers.get("Origin")!=SITE:h.reply(403,"Origin required","text/plain");return True
    try:
        if p=="/claim-profile":
            if not enabled():h.reply(404,"Not found","text/plain");return True
            r=form(h,16000)
            with db() as c:submit_claim(c,r)
        elif p=="/exchange/profile":
            from exchange import auth,csrf
            a=auth(h)
            if not a:return True
            r=form(h,20000)
            if not hmac.compare_digest(r.get("csrf",""),csrf(a)):h.reply(403,"Invalid request","text/plain");return True
            with db() as c:submit_suggestion(c,a,r)
        else:
            if not admin_ok(h):return True
            if h.staff["role"] not in ("reviewer","administrator"):h.reply(403,"Reviewer access required","text/plain");return True
            r=form(h,10000)
            if not hmac.compare_digest(r.get("csrf",""),admin_csrf(h)):h.reply(403,"Invalid request","text/plain");return True
            with db() as c:
                if r.get("type")=="claim":decide_claim(c,int(r["id"]),actor(h),r.get("state"),r.get("note"))
                elif r.get("type")=="suggestion":decide_suggestion(c,int(r["id"]),actor(h),r.get("state"),r.get("note"))
                else:raise ValueError("Invalid type")
        h.reply(200,shell("Request recorded","Private review workflow",p,'<h1>Recorded</h1><p>No public record was automatically changed.</p>',True))
    except (ValueError,KeyError,UnicodeError):h.reply(400,"Invalid request or state transition","text/plain")
    return True
