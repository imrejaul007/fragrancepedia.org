# Fragrancepedia audit remediation

15 December 2026 · Baseline `ab7d5f8` · Scope includes public HTML, search, APIs and release checks.

## Before promoting a build

Use the existing deployment process in [DEPLOYMENT.md](DEPLOYMENT.md). The changes here require application and asset updates. They add no database migrations. Preserve the existing database, secret configuration and volumes. Record the current image and revision before switching builds.

Run the following checks from the repository root. The release check reads public endpoints and exits nonzero on the first failure. The last command checks the deployed host after promotion.

```sh
python -m unittest discover -s tests -v
python scripts/check_public_release.py --origin http://127.0.0.1:18372
python scripts/check_public_release.py --origin https://fragrancepedia.org
```

The release test checks the root sitemap, 29 sourcing pages, the hub, Nigeria API, search crawler policy, two compound questions, calculator validation, duplicate routes and public corrections. The existing CI discovery integration calls the same test against its disposable application. On failure, compare local and public results, confirm the proxy upstream and image revision, then roll back the application image if needed. A repository commit alone cannot establish deployment.

## Finding register

“Implemented” describes code on the branch. Production acceptance still requires a successful release check. “Partial” identifies remaining external data or operation requirements.

| Audit IDs | State | Changes and remaining evidence |
|---|---|---|
| 01–04 | Implemented | All 12 calculation endpoints require explicit values, with named errors and documented OpenAPI examples. REST errors return JSON. The v2 materials list has 24 results per page. The v1 full export remains compatible. |
| 05–08 | Implemented | Preserve chemical labels and exact CAS matches. Rank definitions and intents. Include contextual guides for candles, oud, white musk and IFRA. Audit regression tests cover 29 queries plus four patterns per compound. These are internal retrieval tests. |
| 09 | Verified | The hub and 29 country guides passed the public release check on Hostinger on 17 December 2026. |
| 10–12 | Implemented | Root sitemap children and legacy aliases, full slug matching, direct numbered links to 23 compound result pages. Verify sitemap acceptance in Search Console. |
| 13–14 | Implemented | Feature guides and collections with published content. Use one catalogue and one geographic directory. |
| 15 | Partial | Public GitHub issue link for non-sensitive corrections. A designated human must monitor issues. Keep confidential submissions disabled until the approved privacy channel and contact are operational. |
| 16–17 | Partial | Counts and country navigation follow published evidence. Reviewed catalogue release covers 13 suppliers and five fragrance companies. The buyer listing guide covers consent and withdrawal. Actual buyer listings require documented opt-in. |
| 18 | Partial | The language selector only links current, published translations. Qualified reviewers must approve language editions. |
| 19–20 | Partial | Removed unconditional trade comparison promises and empty registry indexing. Trade figures and actual protocols require reviewed source data. No synthetic observations were published. |
| 21–22 | Partial | Visible editorial status, source scope, public disclosure fields and conflict policy. Supply confirmed information using the four public fields in .env.example. The software cannot verify registration or name a human reviewer. |
| 23–24 | Partial | Historical survey context and current publisher link plus ten worked label comparisons. Independent review, archival permissions and persistent historical sources remain editorial tasks. |
| 25–28 | Implemented | Distinct tool descriptions, complete-word excerpts, scoped RSS title, page-level sources, explicit revision dates where known and navigable 404 pages. Maintain publication.REVISED only when the corresponding content changes. |
| 29 | Implemented | Versioned CSS and navigation script, cache validators for public assets and content, private no-store preserved. Verify repeat visits and real user metrics after release. |
| 30 | Partial | Release smoke tests are repeatable. Multi-region uptime, reverse-proxy redirects and origin logs require production observation. |
| 31 | Implemented | Topic-specific Open Graph artwork using the existing reference library. |
| 32 | Partial | Application status and retrieval events, query-free request logs and local summaries. Actual search coverage, acquisition, AI citations and field performance need authorized platform reports. |

## Monitoring

The application writes one JSON request event to standard output. The search outcome is limited to records, references or empty. It excludes query text and identifiers. Reverse-proxy logging is configured separately. Request counts include automated traffic and do not measure unique visitors or relevance.

```sh
docker compose logs --no-log-prefix --since 24h app | python scripts/summarize_public_metrics.py
```

After release, compare matched weekly samples by template, market and device. Check the sitemap report, selected canonicals, exclusions, impressions, clicks, citation counts when available, and 75th percentile mobile and desktop Web Vitals. Track search failures separately from external referrals. No ranking target can be inferred from passing tests.

## Directory publication

Run `python scripts/business_release.py` inside the operator container using the tested app image. Check the preview and use `--apply` to publish only unchanged, unlinked drafts. An edited draft or a previously withdrawn profile requires individual review. Keep the private database backup from the release. After publishing, run `python scripts/check_public_release.py --origin https://fragrancepedia.org --check-directory` to cross-check the 18 profiles against the public API, citations, markup and sitemap. If a profile must be withdrawn, withdraw it promptly and adjust the expected set after editorial review. Never restore a withdrawn profile to make a check pass.

## Publication dependencies

- Use [the starter workflow](STARTER_DATA.md) to stage evidence, then check business roles, consent, ownership, source rights, dates and conflicts before publishing.
- Use [the translation workflow](LOCALIZATION.md) with distinct translators and reviewers. Stale versions should remain excluded.
- Use [the source workflow](DATA_SOURCES.md) for trade observations. Missing observations are distinct from zero-valued trade.
- Public correction issues must never contain customer data, evidence files, unpublished business details or confidential requests.
