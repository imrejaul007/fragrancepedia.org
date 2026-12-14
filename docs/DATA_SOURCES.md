# Scientific and international trade data
Official integration references: PubChem PUG REST https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest and UN Comtrade API https://comtrade.un.org/en/api-docs. PubChem contributor rights https://pubchem.ncbi.nlm.nih.gov/docs/data-sources. Preview trade API is rate-limited and does not constitute full licensed bulk coverage. Check actual source reuse terms before redistribution.
Operator commands via migration service:
- python data_sources.py pubchem CID --actor NAME --terms "Reviewed terms" (creates private snapshot and draft chemical record).
- python data_sources.py comtrade REPORTER_M49 YEAR M --classification H6 --actor NAME --terms "Reviewed terms" (private annual world-partner HS330290 snapshot; M imports, X exports).
- python data_sources.py approve-trade BATCH_ID --reviewer OTHER_NAME --methodology "Scope and quality review" --rights "Documented redistribution permission" (separate reviewer).
- python data_sources.py withdraw-trade ROW_ID.
No external datasets were fetched in development. Operator must inspect flags, dimensions, classification and revisions, source rights, coverage and completeness; never treat HS330290 as fragrance oil retail revenue or a precise market-size proxy. Public view serves approved rows only. No API keys embedded.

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
