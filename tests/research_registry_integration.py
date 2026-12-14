"""Synthetic CI-only protocol; never load this fixture into production."""
from datetime import datetime,timezone
from server import db
from research_registry import create,register,add_sample,observe,publish_results,withdraw,search
def main():
    with db() as c:
        create(c,dict(slug="ci-only-study",title="CI synthetic study",question="Synthetic fixture question",method="Synthetic method fixture",endpoints="Fixture endpoint",limitations="Synthetic only",funding_disclosure="CI fixture",public_authors="CI fixture",rights_note="CI fixture only"),"ci-operator")
        assert not c.execute("SELECT 1 FROM public_research_protocols WHERE slug='ci-only-study'").fetchone()
        try:register(c,"ci-only-study","ci-operator");raise AssertionError("Self approval allowed")
        except ValueError:pass
        register(c,"ci-only-study","ci-protocol-reviewer")
        r=c.execute("SELECT * FROM public_research_protocols WHERE slug='ci-only-study'").fetchone()
        assert r["state"]=="registered" and r["result_summary"] is None
        result=dict(summary="Synthetic test summary",limitations="Synthetic test limitations",evidence_reference="CI fixture",publication_rights_confirmed=True,privacy_reviewed=True)
        try:publish_results(c,"ci-only-study",result,"ci-results-reviewer");raise AssertionError("Results without observations allowed")
        except ValueError:pass
        add_sample(c,"ci-only-study",dict(sample_code="CI-S1",material_reference="CI private material",batch_reference="CI private batch",condition_note="Synthetic fixture"),"ci-lab")
        observe(c,"ci-only-study",dict(sample_code="CI-S1",endpoint="synthetic",observed_value="fixture",unit="none",method_note="fixture",evidence_reference="CI evidence",observed_at=datetime.now(timezone.utc).isoformat()),"ci-lab")
        try:publish_results(c,"ci-only-study",result,"ci-lab");raise AssertionError("Lab self-review allowed")
        except ValueError:pass
        publish_results(c,"ci-only-study",result,"ci-results-reviewer")
        r=c.execute("SELECT * FROM public_research_protocols WHERE slug='ci-only-study'").fetchone()
        assert r["state"]=="results-reviewed" and "result_evidence_reference" not in r and "operator" not in r
        withdraw(c,"ci-only-study","ci-reviewer")
        assert not c.execute("SELECT 1 FROM public_research_protocols WHERE slug='ci-only-study'").fetchone()
    print("Research registration, evidence gates, review and withdrawal passed")
if __name__=="__main__":main()
