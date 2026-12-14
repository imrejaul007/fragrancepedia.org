"""Staff accounts are provisioned by an authorized VPS operator, never by a public form."""
import argparse,base64,getpass,hashlib,hmac,os,re,secrets
from server import db
ROLES=("editor","reviewer","administrator")
def password_hash(password,salt=None):
    if len(password)<16 or len(password)>256:raise ValueError("Password must be 16–256 characters")
    salt=salt or secrets.token_bytes(16)
    digest=hashlib.scrypt(password.encode(),salt=salt,n=16384,r=8,p=1,dklen=32)
    return salt.hex()+":"+digest.hex()
def verify(password,stored):
    try:return hmac.compare_digest(password_hash(password,bytes.fromhex(stored.split(":")[0])),stored)
    except (ValueError,TypeError):return False
def provision(username,name,role,password):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,63}",username) or not name.strip() or role not in ROLES:raise ValueError("Invalid staff identity")
    stored=password_hash(password)
    with db() as c:
        c.execute("INSERT INTO staff_accounts(username,display_name,role,password_hash) VALUES (%s,%s,%s,%s) ON CONFLICT(username) DO UPDATE SET display_name=excluded.display_name,role=excluded.role,password_hash=excluded.password_hash,active=true",(username,name,role,stored))
        c.execute("INSERT INTO staff_events(username,action) VALUES (%s,'provision-or-rotate')",(username,))
def authenticate(header):
    try:
        if not header.startswith("Basic ") or len(header)>4096:return None
        username,password=base64.b64decode(header[6:],validate=True).decode().split(":",1)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,63}",username) or not 16<=len(password)<=256:return None
        with db() as c:r=c.execute("SELECT username,display_name,role,password_hash FROM staff_accounts WHERE username=%s AND active",(username,)).fetchone()
        # Use a dummy hash computation for nonexistent accounts.
        stored=r["password_hash"] if r else ("00"*16+":"+"00"*32)
        return r if verify(password,stored) else None
    except (ValueError,UnicodeError):return None
def token(account):return hmac.new(account["password_hash"].encode(),("fp-admin-v2:"+account["username"]).encode(),hashlib.sha256).hexdigest()
def may_write(role,path,fields):
    if role=="administrator":return True
    if path in ("/admin/import","/admin/edit","/admin/source","/admin/relation"):return role in ("editor","reviewer")
    if path=="/admin/document":return role=="reviewer" or (role=="editor" and fields.get("verification")=="unverified")
    if path in ("/admin/transition","/admin/market","/admin/inbox"):return role=="reviewer"
    return False
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("action",choices=["provision","disable"]);p.add_argument("username");p.add_argument("--name");p.add_argument("--role",choices=ROLES);a=p.parse_args()
    if a.action=="disable":
        with db() as c:
            c.execute("UPDATE staff_accounts SET active=false WHERE username=%s",(a.username,))
            c.execute("INSERT INTO staff_events(username,action) VALUES (%s,'disabled')",(a.username,))
    else:
        if not a.name or not a.role:p.error("Name and role required")
        pw=getpass.getpass("New staff password: ")
        if pw!=getpass.getpass("Repeat password: "):raise SystemExit("Passwords do not match")
        provision(a.username,a.name,a.role,pw)
