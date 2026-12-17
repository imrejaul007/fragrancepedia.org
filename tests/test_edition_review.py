import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock, patch
from content import SOURCE_REVIEW, SOURCES
from localization import LOCALES, LABELS, RTL, PAGE_SIZE, get
from scripts.stage_checklist import validate


class EditionReviewTests(unittest.TestCase):
    def test_deployment_script_syntax(self):
        import subprocess
        subprocess.run(["bash","-n","ship"],check=True)
        import tempfile
        with tempfile.TemporaryDirectory() as work:
            result=subprocess.run(["bash",str(Path("ship").resolve())],cwd=work,capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertIn("Wrong installation",result.stderr)
        for name in ("release-app.sh","publish-directory.sh"):
            subprocess.run(["bash","-n","scripts/"+name],check=True)

    def test_sources_match_checked_drafts(self):
        rows=json.loads(Path("data/industry-source-drafts.json").read_text())
        drafts={r["slug"]:r for r in rows if r["kind"]!="manufacturers"}
        register=SOURCE_REVIEW["records"]
        self.assertEqual(len(register),7)
        self.assertEqual(set(drafts),{r["slug"] for r in register})
        for ref in register:
            draft=drafts[ref["slug"]]
            self.assertEqual(ref["reference"],draft["source_url"])
            self.assertEqual(ref["draft_sha256"],hashlib.sha256(json.dumps(draft,sort_keys=True).encode()).hexdigest())
            self.assertIn((ref["title"],ref.get("tutorial",ref["reference"]),ref["scope"]),SOURCES)
            self.assertTrue(ref["reference"].startswith("https://"))

    def test_language_pack(self):
        pack=validate()
        self.assertEqual(set(LABELS),set(LOCALES))
        self.assertEqual(len(LABELS),17)
        self.assertEqual(len(set(r["body"] for r in pack["translations"].values())),17)
        for lang, labels in LABELS.items():
            self.assertEqual(set(labels),set(LABELS["ar"]))
            self.assertTrue(all(v.strip() for v in labels.values()))
            row=pack["translations"][lang]
            self.assertEqual(len(row["body"].split("\n\n")),3)
            self.assertIn("IFRA",row["body"].split("\n\n")[1])
            self.assertNotIn("\ufffd",str(row))

    def directory(self,lang,rows,page="1"):
        handler=MagicMock()
        with patch("localization.db") as db:
            db.return_value.__enter__.return_value.execute.return_value.fetchall.return_value=rows
            self.assertTrue(get(handler,"/lang/"+lang,{"page":[page]}))
        return handler.reply.call_args.args[:2]

    def test_language_pages(self):
        for lang,t in LABELS.items():
            status,html=self.directory(lang,[])
            self.assertEqual(status,200)
            self.assertIn(t["empty"],html)
            self.assertIn(t["skip"],html)
            self.assertIn('noindex,follow',html)
            self.assertIn('dir="'+("rtl" if lang in RTL else "ltr")+'"',html)
            self.assertNotIn("Skip to content",html)
            self.assertIn(t["corrections"],html)

    def test_continuation(self):
        records=[dict(kind="encyclopedia",slug="entry-"+str(i),title="Item",summary="Text") for i in range(PAGE_SIZE+1)]
        _,first=self.directory("fr",records)
        self.assertIn('rel="next" href="/lang/fr?page=2"',first)
        self.assertNotIn('entry-24"',first)
        _,second=self.directory("fr",records[-1:],"2")
        self.assertIn('rel="prev" href="/lang/fr"',second)
        self.assertIn('/lang/fr?page=2"',second)
        self.assertNotIn('rel="next"',second)
        for page in ("0","-1","2","word","1234567"):
            self.assertEqual(self.directory("fr",[],page)[0],404)
