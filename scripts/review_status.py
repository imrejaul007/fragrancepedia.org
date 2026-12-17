"""Compare production editorial text with the reviewed versions. Report only totals."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from server import db
from scripts.stage_checklist import validate
from record_ops import clean_record


def status(c):
    pack=validate()
    base=pack["source"]
    source=c.execute("""SELECT id,slug,kind,title,summary,body,source_url,source_title,updated_at
        FROM records WHERE slug=%s AND status='published'""",(base["slug"],)).fetchone()
    matches=0
    if source and all(source[k]==v for k,v in base.items()):
        for r in c.execute("""SELECT locale,title,summary,body FROM translations
            WHERE record_id=%s AND base_updated_at=%s AND status IN ('draft','published')""",
            (source['id'],source["updated_at"])).fetchall():
            target=pack["translations"].get(r["locale"])
            if target and all(r[k]==v for k,v in target.items()):
                matches+=1
    originals=json.loads((ROOT/"data/industry-source-drafts.json").read_text())
    technical=0
    for item in originals:
        if item["kind"]=="manufacturers":
            continue
        row=c.execute("""SELECT slug,kind,title,summary,body,source_url,source_title,country_code,public_data
            FROM records WHERE slug=%s AND status IN ('draft','published')""",(item["slug"],)).fetchone()
        if row and clean_record(row)==clean_record(item):
            technical+=1
    return {"matching_translations":matches,"matching_technical":technical}


if __name__=="__main__":
    with db() as c:
        c.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        totals=status(c)
    print(json.dumps(totals))
    if totals!={"matching_translations":17,"matching_technical":7}:
        print("Editorial versions differ. Preserve the database and request a fresh review.")
