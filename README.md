# Fragrancepedia.org
Nonprofit initiative for evidence-based fragrance oil education and industry discovery.
See docs/DEPLOYMENT.md for the isolated Hostinger setup. See docs/EDITORIAL.md and docs/SECURITY.md for controlled publication and launch gates.
Built: 21 public departments, ISO country directory, PostgreSQL migrations, restricted operator dashboard, JSON/CSV/XLSX draft intake, claim sources and relationships, document metadata, private submission queue (disabled default), source-reviewed supplier matching, arithmetic tools, aggregated price observations, public REST and experimental MCP interface. Not a populated encyclopedia or live research institute yet.

## Extended platform
See docs/EXCHANGE.md, docs/LOCALIZATION.md, docs/DATA_SOURCES.md and docs/PRIVATE_EVIDENCE.md. These features are code-level workflows; do not confuse technical implementation with verified live business data, registration, or research results.

## Hostinger database bootstrap
See [isolated VPS setup](docs/HOSTINGER_BOOTSTRAP.md). The database-only mode does not change DNS or start the public app. A real server session is required.

## Aroma compound reference
Use `/materials` to search by CAS number, synonym, molecular formula or full Standard InChIKey. The comparison tool keeps formula matches distinct. Each identity links to its NIST Chemistry WebBook record. The accompanying comparison notes are editorial explanations of chemical names and structures. They do not assess supplier batches, purity or use levels.

The read-only API exposes `/api/v1/materials?q=106-24-1` and `/api/v1/materials/geraniol`. The MCP tool is `search_aroma_compounds`. These curated reference entries are versioned in compound_data.py, independent of the moderated records API. Updating this reference requires an application rebuild. It never publishes database drafts.

### Name and number checks

Open `/materials/check`, query `/api/v1/materials/check?name=Geraniol&cas=106-25-2`
or call MCP `check_compound_identity` with two strings, `name` and `cas`. The example
deliberately pairs geraniol with the number for nerol. Both records are returned so
the reader can compare the NIST entries. All checks run locally without storing
submissions in the database. Queries can appear in URL history and server logs.
Use public chemical identifiers only.

A `match` requires a listed name or alias and the same reference record for the number.
A `mismatch` means two known, different records. Treat `unknown_name`, `unknown_cas`,
`invalid_format` and `invalid_checksum` as unresolved. A successful check cannot
authenticate the batch. See the [CAS calculation](https://www.cas.org/training/documentation/chemical-substances/checkdig).

## Trade research
See [data sources](docs/DATA_SOURCES.md) for the private annual import and export pilot,
coverage audit, and reviewed public projection. Original data remains in PostgreSQL.
The source-linked trade explorer at `/trade-statistics` shares its filters with
`/api/v1/trade-statistics` and the MCP tool `get_trade_statistics`.

## December 2026 audit follow-up

See [the remediation register and release checks](docs/AUDIT_REMEDIATION.md) for the 32 findings, validation commands and pending publication inputs. Calculator clients must now submit every required numeric parameter exactly once. Use the concrete operations in `/openapi.json`. Compact compound search is available at `/api/v2/materials?page=1`. The original v1 bulk endpoint remains available.
