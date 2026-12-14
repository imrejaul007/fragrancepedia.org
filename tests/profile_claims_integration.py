"""Run against the disposable CI database as the restricted runtime role."""
from server import db
from profile_claims import submit_claim,decide_claim,submit_suggestion,decide_suggestion
from staff import password_hash
def main():
    with db() as c:
        r=c.execute("INSERT INTO records(slug,kind,title,summary,source_url,source_title,status,reviewer,reviewed_at,evidence_status) VALUES ('ci-claim-business','suppliers','CI business','Synthetic CI fixture','https://example.org','Fixture','published','ci',now(),'source-reviewed') RETURNING id").fetchone()
        record_id=r["id"]
        claim=submit_claim(c,dict(slug="ci-claim-business",contact_name="CI representative",business_email="ci@example.org",authorization_statement="Synthetic test authorization",consent="yes"))
        decide_claim(c,claim,"ci-reviewer","verified","CI synthetic evidence reference")
        decide_claim(c,claim,"ci-reviewer","revoked","CI synthetic revocation")
        row=c.execute("SELECT state FROM profile_claims WHERE id=%s",(claim,)).fetchone()
        assert row["state"]=="revoked"
        assert c.execute("SELECT title FROM records WHERE id=%s",(record_id,)).fetchone()["title"]=="CI business"
        # Partner accounts are operator-provisioned; insert happens in the owner service only.
    print("Claim submission, review and revocation passed")
if __name__=="__main__":main()
