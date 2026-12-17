# Editorial workflows
All imports are drafts. Use the private role-based dashboard at /admin (when explicitly enabled) or operator CLI. Import JSON, CSV or XLSX: slug, kind, title, summary, body, country_code, source_url, source_title, optional public_data (JSON object). Maximum 1000 rows; duplicate slugs fail transaction. No personal data in public fields. Applications and export_markets use comma-separated labels and ISO alpha-2 codes respectively.
CLI: docker compose run --rm -v /secure/import.xlsx:/tmp/import.xlsx:ro migrate python manage.py import /tmp/import.xlsx --actor "Named editor". Publish with manage.py publish SLUG --actor NAME --confirm-reviewed, and --buyer-consent only for documented opt-in. Review source rights, affiliations and factual accuracy. Withdraw before correcting and reopen through admin. Claim sources, relations and document metadata may be added to drafts in admin.
Reviews and rankings locked until independent governance and genuine evidence checks exist. Never invent data, testimonials, order history, laboratory findings or compliance documents. Public price observations require reviewed source, comparable terms, permission and minimum three source organizations per group. Original research must have real methods, samples and authors. No claim of registered nonprofit status until documentation exists.

## Buyer authorization

Before publishing, check the authority of the consenting representative, the exact
public wording, the intended data feeds and any withdrawal. Keep the original
in restricted storage. Supply --buyer-consent, --consent-date YYYY-MM-DD and
--consent-sha256 with the lowercase SHA-256 digest of that evidence. The digest
and date live only in the revision snapshot. They enable comparison with the
original and do not establish authenticity. Withdrawal clears current consent.
The next version requires a fresh authorization check.

Run python scripts/review_status.py in the application container to compare
the staged checklist and seven technical records against the reviewed text.
Counts indicate matches only. The script cannot approve or publish records.
The dated translation comparisons in data/checklist-review.json bind the English
text and each translation to a digest and flag language-specific review points.
