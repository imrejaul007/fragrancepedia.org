# Prospective daily editorial receipt gate
Review-only candidate, no genuine receipt or published record. Migration 013 adds a
persistent flag for explicitly managed daily editorial drafts. Legacy records and
fixed historical AI reference release are not recategorized. Use the explicit
editorial intake, not generic import, for every new daily manuscript after the
migration; ordinary unflagged legacy import remains a separate workflow and
must not be used to bypass the gate.

Dry-run review of a clean JSON array uses editorial_gate.canonical_payload and
payload_digest([row]) per exact record. Intake command, when duly authorized:
manage.py import FILE --actor NAME --editorial-drafts. Every row remains draft
and the flag survives edits/reopening; current public records queries, search,
API and sitemap already require published status. No route or sitemap insertion
is needed. Never inspect or expose private evidence through public response.

An authorized operator must verify actual original qualified review, authorship,
source scope, affiliations, rights, and exact content against the private
evidence digest; keep the receipt outside Git and the web root. Receipt fields:
site, locale=en, slug, kind, status=reviewed, confirmed_qualified_review,
payload_sha256 (canonical single row), named_editor, private_evidence_reference,
private_evidence_sha256, review_scope, reviewed_on (ISO date), rights_confirmed,
affiliation_disclosure_checked. The digest verifies correspondence only.
No actual reviewer, fixture, or approval registry is created here.

A separate operator action is required: manage.py publish SLUG --actor OPERATOR
--confirm-reviewed --editorial-receipt PRIVATE_FILE --confirm-original-receipt-verified.
No approval can be inferred from a generic reviewer role or test. Reopened
records remain gated and must be checked again. Existing linked documents, sources, relations and translations block the controlled publish because they are not covered by the row digest. No linked source/translation
release or qualified verification inferred; independent rights/locale checks
still required. Before rollout execute the actual migration and PostgreSQL
integration tests on isolated data, review legacy clients and all direct SQL
writers, verify draft exclusion from public routes/search/API/sitemap, then
verify actual host and rollback. Do not publish if ownership, authority or
receipt is unresolved.
