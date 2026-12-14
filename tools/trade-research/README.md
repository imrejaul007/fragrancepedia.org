# Fragrancepedia trade intelligence v0.1 — operator tooling
Date: 2026-12-14. This public directory contains query plans and methods only, not trade observations, derived numerical rankings, private commercial strategies or raw snapshots. No records have been approved, no rights clearance is asserted, and no database import is implied by this commit.

The initial planned cohort comprises 83 reporter ISO labels and 498 annual world-partner HS330290 H6 import/export queries (2023–2025). NOT_FETCHED means unexecuted, never zero or missing trade. It is a pilot cohort, not complete world coverage. Reporter ISO labels are resolved against the official reference at execution, not assumed to equal ISO numeric codes. The HS scope register identifies future research, not enabled commodities. Existing data_sources.py supports only 330290.

## Run
From repository root:
```sh
python tools/trade-research/stage_private.py --actor 'ACTUAL OPERATOR' --terms 'Actual reviewed terms reference' --limit 1
```
Dry run requires no network. Only in an authorized migration environment, after verifying data availability, source access rights, quota, reporter mapping and internal-use permissions, add --execute. Use explicit bounded --offset and --limit; store output and private snapshots securely. Stop on errors. A successful snapshot is not a verified observation. Do not run approve-trade without actual independent review and documented reuse rights. See [validation](VALIDATION.md) and [existing contract](../../docs/DATA_SOURCES.md).

## Official references
- UN Comtrade API: https://comtrade.un.org/en/api-docs
- Availability: https://comtrade.un.org/en/data-availability
- Reporter reference: https://comtradeapi.un.org/files/v1/app/reference/Reporters.json
- Reporter territories: https://uncomtrade.org/docs/reporter-country-codes-and-their-custom-areas/
- UN M49: https://unstats.un.org/unsd/methodology/m49/overview/
- WCO HS 2022 Chapter 33: https://www.wcoomd.org/-/media/wco/public/global/pdf/topics/nomenclature/instruments-and-tools/hs-nomenclature-2022/2022/0633_2022e.pdf
- WITS historical H0 reference query: https://wits.worldbank.org/trade/comtrade/en/country/ALL/year/2024/tradeflow/Imports/partner/WLD/product/330290
- Rights: https://uncomtrade.org/docs/policy-on-comtrade-data-use/ and https://comtrade.un.org/en/license-agreement

H0 historical references are not native H6 snapshots; never relabel them. WITS derives its data from Comtrade, so comparisons are reconciliation, not independent corroboration. HS330290 is a broad industrial odoriferous-mixture category, not retail fragrance oil sales. Regional gross imports include intra-region trade. Missing data must not be replaced with zero. Nonprofit status does not confer redistribution rights. Request written clearance from comtrade@un.org for intended publication, downloadable records, API and AI feeds. Keep affiliated commercial planning separate from neutral editorial research.
