# Scientific and international trade data
Official integration references: PubChem PUG REST https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest and UN Comtrade API https://comtrade.un.org/en/api-docs. PubChem contributor rights https://pubchem.ncbi.nlm.nih.gov/docs/data-sources. Preview trade API is rate-limited and does not constitute full licensed bulk coverage. Check actual source reuse terms before redistribution.
Operator commands via migration service:
- python data_sources.py pubchem CID --actor NAME --terms "Reviewed terms" (creates private snapshot and draft chemical record).
- python data_sources.py comtrade REPORTER_M49 YEAR M --classification H6 --actor NAME --terms "Reviewed terms" (private annual world-partner HS330290 snapshot; M imports, X exports).
- python data_sources.py approve-trade BATCH_ID --reviewer OTHER_NAME --methodology "Scope and quality review" --rights "Documented redistribution permission" (separate reviewer).
- python data_sources.py withdraw-trade ROW_ID.
Operators must inspect flags, dimensions, classification and revisions, source rights, coverage and completeness; never treat HS330290 as fragrance oil retail revenue or a precise market-size proxy. Public view serves approved rows only. No API keys embedded.

## Private native H6 pilot

Run `python trade_pilot.py` for a network-free manifest check. In the migrate service add
`--execute --actor "operator identity" --terms "internal use policy reviewed and date"`.
Use --year and --flow for one slice, or --size to reduce the number of reporter codes per request.
The pilot uses the UN Comtrade HS preview with explicitly mapped reporter codes for one annual flow
and commodity per request, with at least five seconds between calls. See https://comtrade.un.org/en/api-docs
and https://uncomtrade.org/docs/policy-on-comtrade-data-use/. Stop on service errors.
Only records marked as original H6 enter the review candidate set.
The stored JSON envelope preserves the preview result, requested labels, matching official
reference rows and the reference file digest. Missing rows stay absent. No raw figures go to logs.
The older single-reporter tool is separate and may omit ISO labels.

Approval of a pilot batch covers every eligible row in that batch. Inspect the complete response,
including estimates, coverage, source releases and territorial scope. Use a separate reviewer
and documented reuse rights covering the intended distribution. Withhold the batch if any eligible
row is disputed. Never infer publication rights from internal access.

Run `docker compose run --rm -T --no-deps migrate python trade_coverage.py` to recheck
the latest private pilot response per reporter, year and flow. Add `--reporter ARE` for a single
reporter. This prints counts only and exits nonzero for unfetched cells. The pending_review
category describes source eligibility, regardless of later editorial decisions.

The website, REST and MCP interfaces use only public_trade_indicators. The API accepts
reporter (ISO alpha-3), year, flow (M or X), classification (H0–H6) and page. Follow
has_more for pages of 24. Internal rights notes and reviewer identifiers are excluded.

## Review before release

Use the migration service in the dedicated Fragrancepedia project.

```sh
docker compose run --rm -T --no-deps migrate python trade_review.py
docker compose run --rm -T --no-deps migrate python trade_review.py --reporter ARE --year 2025 --flow M --details
```

The audit uses a read-only transaction. It revalidates the source URL and dimensions,
takes the newest response for each planned cell and prints counts. A missing fetch
returns exit status 1. The optional private worklist adds batch IDs and reporter labels.
Keep the output in the restricted operator environment. No values, credentials, names
or rights notes are printed.

Eligibility is a source check. It does not track publication decisions. Flags may overlap.
An aggregate can be legitimate for world trade. Unknown flags indicate missing metadata.
Estimated net weight says nothing about whether the USD value was estimated.
Inspect missing and zero weights separately. The screen compares adjacent years only for
the same reporter code, flow and native H6 scope. A doubling or halving in either value
or weight prompts inspection, as does movement from zero. These are editorial thresholds.
Review the original release, units, territory and revisions before drawing conclusions.
No command here grants approval. Keep the batch private until independent review and
documented rights cover all intended outputs, including derived comparisons.

## Comparing reviewed observations

Use /trade-statistics/compare or GET /api/v1/trade-statistics/compare with reporter=ARE,
year=2025, flow=M and classification=H6. The MCP tool compare_trade_years takes the
same four required strings. Only the reviewed public view is queried. The later year
is 1991 through 2100. The response includes the source queries and methodology.
A matched pair gives a nominal USD difference and a percentage rounded to two decimal
places, both as decimal strings. With zero_base the percentage is null. With
missing_observation or ambiguous_reporter both changes are null. Neither changes
in purchasing power nor overlapping customs territories are adjusted for.

## HS 330290 historical comparison checked 17 December 2026

The five-market educational comparison reports original calculations of change
in percentage terms and millions of USD. Each calculation uses the world import
row for 2023 and 2024, as linked on the page, rounded after subtraction and
division. The Germany base was refreshed against the current WITS table.
No raw table is offered for download. See the [UN guidance on transformed
data](https://uncomtrade.org/docs/re-dissemination-of-data/) and
[WITS conditions](https://wits.worldbank.org/WITS/wits/registration/TermsAndCondtions.aspx).
Do not extend this assessment to a raw WITS export, a paid feed, or an entire
Comtrade database. Check the actual source, product scope, total record count,
access terms, permissions and independent review for each release.
