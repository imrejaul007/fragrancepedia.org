# Fragrancepedia.org
Nonprofit initiative for evidence-based fragrance oil education and industry discovery.
See docs/DEPLOYMENT.md for the isolated Hostinger setup. See docs/EDITORIAL.md and docs/SECURITY.md for controlled publication and launch gates.
Built: 21 public departments, ISO country directory, PostgreSQL migrations, restricted operator dashboard, JSON/CSV/XLSX draft intake, claim sources and relationships, document metadata, private submission queue (disabled default), source-reviewed supplier matching, arithmetic tools, aggregated price observations, public REST and experimental MCP interface. Not a populated encyclopedia or live research institute yet.

## Extended platform
See docs/EXCHANGE.md, docs/LOCALIZATION.md, docs/DATA_SOURCES.md and docs/PRIVATE_EVIDENCE.md. These features are code-level workflows; do not confuse technical implementation with verified live business data, registration, or research results.

## Hostinger database bootstrap
See [isolated VPS setup](docs/HOSTINGER_BOOTSTRAP.md). The database-only mode does not change DNS or start the public app. A real server session is required.

## Aroma compound reference
Use `/materials` to search by CAS number, synonym or molecular formula. The comparison tool keeps formula matches distinct. Each identity links to its NIST Chemistry WebBook record. The accompanying comparison notes are editorial explanations of chemical names and structures. They do not assess supplier batches, purity or use levels.

The read-only API exposes `/api/v1/materials?q=106-24-1` and `/api/v1/materials/geraniol`. The MCP tool is `search_aroma_compounds`. These curated reference entries are versioned in materials.py, independent of the moderated records API. Updating this reference requires an application rebuild. It never publishes database drafts.

## Trade research
See [data sources](docs/DATA_SOURCES.md) for the private annual import and export pilot,
coverage audit, and reviewed public projection. Original data remains in PostgreSQL.
The source-linked trade explorer at `/trade-statistics` shares its filters with
`/api/v1/trade-statistics` and the MCP tool `get_trade_statistics`.
