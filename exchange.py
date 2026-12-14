"""Private, opt-in business exchange. No payments, public RFQs or automatic endorsement."""
import os,re,base64,hmac,hashlib,argparse,getpass,json
from datetime import date
from decimal import Decimal
from urllib.parse import urlsplit
from server import db,e,shell,SITE
from staff import password_hash,verify

def enabled():return os.getenv("FP_EXCHANGE_ENABLED")=="1"
def provision(username,slug,role,password):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,63}",username) or role not in ("buyer","supplier"):raise ValueError("Invalid account")
    with db() as c:
        r=c.execute("SELECT id,kind FROM records WHERE slug=%s AND status='published'",(slug,)).fetchone()
        if not r or r["kind"] not in (("buyers",) if role=="buyer" else ("suppliers","manufacturers")):raise ValueError("Reviewed eligible company required")
        old=c.execute("SELECT company_id,role FROM partner_accounts WHERE username=%s",(username,)).fetchone()
        if old and (old["company_id"]!=r["id"] or old["role"]!=role):raise ValueError("Cannot transfer a username")
        c.execute("INSERT INTO partner_accounts(username,company_id,role,password_hash) VALUES (%s,%s,%s,%s) ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash,active=true",(username,r["id"],role,password_hash(password)))
def auth(h):
    if not enabled():h.reply(404,"Not found","text/plain");return None
    try:
        header=h.headers.get("Authorization","")
        if not header.startswith("Basic ") or len(header)>4096:raise ValueError()
        u,p=base64.b64decode(header[6:],validate=True).decode().split(":",1)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,63}",u) or not 16<=len(p)<=256:raise ValueError()
        with db() as c:r=c.execute("""SELECT a.username,a.company_id,a.role,a.password_hash,r.title FROM partner_accounts a JOIN records r ON r.id=a.company_id WHERE a.username=%s AND a.active AND r.status='published' AND ((a.role='buyer' AND r.kind='buyers' AND r.public_consent) OR (a.role='supplier' AND r.kind IN ('suppliers','manufacturers')))""",(u,)).fetchone()
        if verify(p,r["password_hash"] if r else "00"*16+":"+"00"*32) and r:return r
    except (ValueError,UnicodeError):pass
    h.send_response(401);h.send_header("WWW-Authenticate",'Basic realm="Fragrancepedia private exchange"');h.send_header("Cache-Control","no-store");h.send_header("Content-Length","0");h.end_headers()
    return None
def csrf(a):return hmac.new(a["password_hash"].encode(),("fp-trade-v1:"+a["username"]).encode(),hashlib.sha256).hexdigest()
def rfq(c,a,id,lock=False):
    # All read and write operations use this authorization check, including messages.
    q="""SELECT q.* FROM trade_rfqs q WHERE q.id=%s AND ((%s='buyer' AND q.buyer_id=%s) OR (%s='supplier' AND EXISTS (SELECT 1 FROM trade_invites i WHERE i.rfq_id=q.id AND i.supplier_id=%s)))"""
    return c.execute(q+(" FOR UPDATE OF q" if lock else ""),(id,a["role"],a["company_id"],a["role"],a["company_id"])).fetchone()
def event(c,id,a,action,detail=None):
    detail=detail or {}
    ev=c.execute("INSERT INTO trade_events(rfq_id,actor,action,detail) VALUES (%s,%s,%s,%s::jsonb) RETURNING id",(id,a["username"],action,json.dumps(detail))).fetchone()["id"]
    if action=="created":return
    q=c.execute("SELECT buyer_id FROM trade_rfqs WHERE id=%s",(id,)).fetchone()
    companies={q["buyer_id"]} if a["role"]=="supplier" else set()
    if a["role"]=="buyer":
        if action in ("message","invited"):companies.add(detail["supplier_id"])
        elif action in ("selected","closed"):companies.update(x["supplier_id"] for x in c.execute("SELECT supplier_id FROM trade_invites WHERE rfq_id=%s",(id,)).fetchall())
    for company in companies:
        c.execute("""INSERT INTO partner_notifications(event_id,username,rfq_id,kind) SELECT %s,p.username,%s,%s FROM partner_accounts p WHERE p.company_id=%s AND p.active AND p.username<>%s ON CONFLICT DO NOTHING""",(ev,id,action,company,a["username"]))
def txt(r,k,n=3000):
    s=r.get(k,"").strip()
    if not 1<=len(s)<=n:raise ValueError("Invalid "+k)
    return s
def number(r,k,zero=False):
    v=Decimal(txt(r,k,32))
    if not v.is_finite() or v<0 or (not zero and v==0) or v>1000000000:raise ValueError("Invalid "+k)
    return v
def valid_date(r,k):
    d=date.fromisoformat(txt(r,k,10))
    if d<date.today():raise ValueError("Date in past")
    return d
def act(a,action,r):
    import pycountry
    with db() as c:
        if action=="read-notice":
            c.execute("UPDATE partner_notifications SET read_at=now() WHERE id=%s AND username=%s AND read_at IS NULL",(int(r["notice_id"]),a["username"]))
            return None
        if action=="create":
            if a["role"]!="buyer":raise PermissionError()
            country=txt(r,"destination_country",2).upper()
            if not pycountry.countries.get(alpha_2=country):raise ValueError("Invalid country")
            x=c.execute("""INSERT INTO trade_rfqs(buyer_id,title,application,specification,quantity_kg,destination_country,deadline,created_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id""",(a["company_id"],txt(r,"title",150),txt(r,"application",100),txt(r,"specification",6000),number(r,"quantity_kg"),country,valid_date(r,"deadline"),a["username"])).fetchone()
            event(c,x["id"],a,"created");return x["id"]
        id=int(r["rfq_id"]);q=rfq(c,a,id,True)
        if not q:raise PermissionError()
        if action=="close":
            if a["role"]!="buyer" or q["state"]=="closed":raise PermissionError()
            c.execute("UPDATE trade_rfqs SET state='closed' WHERE id=%s",(id,));c.execute("UPDATE trade_quotes SET state='declined' WHERE rfq_id=%s AND state='offered'",(id,));event(c,id,a,"closed");return id
        if action=="message":
            if q["state"]=="closed":raise ValueError("Closed RFQ")
            supplier=a["company_id"] if a["role"]=="supplier" else int(r["supplier_id"])
            if not c.execute("SELECT 1 FROM trade_invites WHERE rfq_id=%s AND supplier_id=%s",(id,supplier)).fetchone():raise PermissionError()
            c.execute("INSERT INTO trade_messages(rfq_id,supplier_id,sender,body) VALUES (%s,%s,%s,%s)",(id,supplier,a["username"],txt(r,"body",4000)));event(c,id,a,"message",{"supplier_id":supplier});return id
        if q["state"]!="open" or q["deadline"]<date.today():raise ValueError("RFQ no longer open")
        if action=="invite":
            if a["role"]!="buyer":raise PermissionError()
            s=c.execute("""SELECT r.id FROM records r WHERE r.slug=%s AND r.status='published' AND r.kind IN ('suppliers','manufacturers') AND EXISTS(SELECT 1 FROM partner_accounts p WHERE p.company_id=r.id AND p.role='supplier' AND p.active)""",(txt(r,"supplier_slug",160),)).fetchone()
            if not s:raise ValueError("Active participating supplier required")
            c.execute("INSERT INTO trade_invites(rfq_id,supplier_id) VALUES (%s,%s) ON CONFLICT DO NOTHING",(id,s["id"]));event(c,id,a,"invited",{"supplier_id":s["id"]})
        elif action=="quote":
            if a["role"]!="supplier":raise PermissionError()
            currency=txt(r,"currency",3).upper()
            if not pycountry.currencies.get(alpha_3=currency):raise ValueError("Invalid currency")
            c.execute("UPDATE trade_quotes SET state='superseded' WHERE rfq_id=%s AND supplier_id=%s AND state='offered'",(id,a["company_id"]))
            c.execute("""INSERT INTO trade_quotes(rfq_id,supplier_id,currency,price_per_kg,shipping_cost,terms,validity,created_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",(id,a["company_id"],currency,number(r,"price_per_kg"),number(r,"shipping_cost",True),txt(r,"terms",4000),valid_date(r,"validity"),a["username"]));event(c,id,a,"quoted")
        elif action=="select":
            if a["role"]!="buyer" or r.get("confirm")!="yes":raise PermissionError()
            quote=c.execute("SELECT id FROM trade_quotes WHERE id=%s AND rfq_id=%s AND state='offered' AND validity>=CURRENT_DATE",(int(r["quote_id"]),id)).fetchone()
            if not quote:raise ValueError("Current quote required")
            c.execute("UPDATE trade_quotes SET state=CASE WHEN id=%s THEN 'selected' ELSE 'declined' END WHERE rfq_id=%s AND state='offered'",(quote["id"],id))
            c.execute("UPDATE trade_rfqs SET state='selected' WHERE id=%s",(id,));event(c,id,a,"selected",{"quote_id":quote["id"]})
        else:raise ValueError("Unknown action")
        return id
def input_(k,v="",area=False):
    return '<label>'+e(k.replace("_"," ").title())+('<textarea name="'+e(k)+'" required>'+e(v)+'</textarea>' if area else '<input name="'+e(k)+'" value="'+e(v)+'" required>')+'</label>'
def form(a,action,body,id=None):
    return '<form method="post" action="/exchange/'+action+'"><input type="hidden" name="csrf" value="'+csrf(a)+'">'+('' if id is None else '<input type="hidden" name="rfq_id" value="'+str(id)+'">')+body+'<button>'+e(action.title())+'</button></form>'
def get(h,p,args):
    if p!="/exchange" and not re.fullmatch(r"/exchange/[0-9]{1,15}",p):return False
    a=auth(h)
    if not a:return True
    with db() as c:
        body='<h1>Private trade exchange</h1><p>'+e(a["title"])+' · '+e(a["role"])+'</p><p>Quotation selection is a sourcing decision, not a purchase contract or payment.</p>'
        if p=="/exchange":
            notices=c.execute("SELECT id,rfq_id,kind,created_at FROM partner_notifications WHERE username=%s AND read_at IS NULL ORDER BY id DESC LIMIT 50",(a["username"],)).fetchall()
            body+='<h2>New activity</h2>'+(''.join('<article class="tile"><a href="/exchange/'+str(n["rfq_id"])+'">'+e(n["kind"])+' · RFQ '+str(n["rfq_id"])+'</a> · '+e(n["created_at"])+form(a,"read-notice",'<input type="hidden" name="notice_id" value="'+str(n["id"])+'">')+'</article>' for n in notices) or '<p>No unread notifications.</p>')
            if a["role"]=="buyer":
                rows=c.execute("SELECT id,title,state FROM trade_rfqs WHERE buyer_id=%s ORDER BY id DESC LIMIT 100",(a["company_id"],)).fetchall()
                body+='<h2>Create sourcing request</h2>'+form(a,"create",''.join(input_(k,"",k=="specification") for k in ("title","application","specification","quantity_kg","destination_country","deadline")))
            else:rows=c.execute("SELECT q.id,q.title,q.state FROM trade_rfqs q JOIN trade_invites i ON i.rfq_id=q.id WHERE i.supplier_id=%s ORDER BY q.id DESC LIMIT 100",(a["company_id"],)).fetchall()
            body+='<h2>My requests</h2>'+''.join('<p><a href="/exchange/'+str(r["id"])+'">'+e(r["title"])+'</a> · '+e(r["state"])+'</p>' for r in rows)
        else:
            id=int(p.split("/")[-1]);q=rfq(c,a,id)
            if not q:h.reply(404,"Not found","text/plain");return True
            body+='<h2>'+e(q["title"])+'</h2><p>'+e(q["specification"])+'</p><p>'+e(q["quantity_kg"])+' kg · '+e(q["destination_country"])+' · '+e(q["state"])+' · deadline '+e(q["deadline"])+'</p>'
            params=[id];extra=""
            if a["role"]=="supplier":extra=" AND i.supplier_id=%s";params.append(a["company_id"])
            invites=c.execute("SELECT i.supplier_id,r.title FROM trade_invites i JOIN records r ON r.id=i.supplier_id WHERE i.rfq_id=%s"+extra+" ORDER BY r.title",params).fetchall()
            if a["role"]=="buyer" and q["state"]=="open" and q["deadline"]>=date.today():
                body+='<h3>Invite participating supplier</h3>'+form(a,"invite",input_("supplier_slug"),id)
                suppliers=c.execute("""SELECT DISTINCT r.slug,r.title FROM records r JOIN partner_accounts a ON a.company_id=r.id WHERE r.status='published' AND r.kind IN ('suppliers','manufacturers') AND a.role='supplier' AND a.active ORDER BY r.title LIMIT 100""").fetchall()
                body+='<p>Participating supplier IDs: '+e(", ".join(s["slug"] for s in suppliers))+'</p>'
            for i in invites:
                sid=i["supplier_id"];body+='<article class="tile"><h3>'+e(i["title"])+'</h3>'
                quotes=c.execute("SELECT id,currency,price_per_kg,shipping_cost,terms,validity,state FROM trade_quotes WHERE rfq_id=%s AND supplier_id=%s ORDER BY id DESC LIMIT 50",(id,sid)).fetchall()
                for x in quotes:
                    body+='<p>'+e(x["state"])+' · '+e(x["currency"])+' '+e(x["price_per_kg"])+'/kg + shipping '+e(x["shipping_cost"])+' · indicative total '+e(x["price_per_kg"]*q["quantity_kg"]+x["shipping_cost"])+' · valid '+e(x["validity"])+' · '+e(x["terms"])+'</p>'
                    if a["role"]=="buyer" and q["state"]=="open" and x["state"]=="offered":body+=form(a,"select",'<input type="hidden" name="quote_id" value="'+str(x["id"])+'"><label><input type="checkbox" name="confirm" value="yes" required> Select for further negotiation; not a purchase contract</label>',id)
                if a["role"]=="supplier" and q["state"]=="open" and q["deadline"]>=date.today():body+=form(a,"quote",''.join(input_(k,"",k=="terms") for k in ("currency","price_per_kg","shipping_cost","validity","terms")),id)
                messages=c.execute("SELECT sender,body,created_at FROM trade_messages WHERE rfq_id=%s AND supplier_id=%s ORDER BY id DESC LIMIT 100",(id,sid)).fetchall()
                body+='<h4>Private thread</h4>'+''.join('<p>'+e(m["sender"])+' · '+e(m["created_at"])+'<br>'+e(m["body"])+'</p>' for m in reversed(messages))
                if q["state"]!="closed":body+=form(a,"message",'<input type="hidden" name="supplier_id" value="'+str(sid)+'">'+input_("body","",True),id)
                body+='</article>'
            if a["role"]=="buyer" and q["state"]!="closed":body+=form(a,"close","",id)
            body+='<p><a href="/exchange">Back to requests</a></p>'
    h.reply(200,shell("Private trade exchange","Private trade exchange",p,body,True));return True
def post(h):
    p=urlsplit(h.path).path.rstrip("/")
    if not p.startswith("/exchange/"):return False
    a=auth(h)
    if not a:return True
    if h.headers.get("Origin")!=SITE:h.reply(403,"Origin rejected","text/plain");return True
    from platform_ext import form as read_form
    try:
        r=read_form(h,24000)
        if not hmac.compare_digest(r.get("csrf",""),csrf(a)):raise PermissionError()
        id=act(a,p.split("/")[-1],r)
        h.reply(200,shell("Saved","Saved","/exchange",'<h1>Saved privately</h1><a href="/exchange'+('/'+str(id) if id else '')+'">Return to exchange</a>',True))
    except PermissionError:h.reply(403,"Access denied","text/plain")
    except (ValueError,KeyError,ArithmeticError):h.reply(400,"Invalid request or current state","text/plain")
    return True
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["provision","disable"]);p.add_argument("username");p.add_argument("--company");p.add_argument("--role",choices=["buyer","supplier"]);a=p.parse_args()
    if a.action=="disable":
        with db() as c:c.execute("UPDATE partner_accounts SET active=false WHERE username=%s",(a.username,))
    else:
        if not a.company or not a.role:p.error("Company and role required")
        pw=getpass.getpass("Partner password: ")
        if pw!=getpass.getpass("Repeat password: "):raise SystemExit("Mismatch")
        provision(a.username,a.company,a.role,pw)
