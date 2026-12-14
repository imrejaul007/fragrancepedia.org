# Product taxonomy and editorial content program — 2026-12-14

## Scope
Fragrancepedia is an independent reference, not a store. Reference catalog navigation was reviewed for discovery of product classes, not for importing the business, sellers, commercial brands, retail listings, photographs, prices, ratings, stock, descriptions or claims. The catalog collection hub reported 33 collections, while its homepage used a different collection count; several collection cards reused broad counts and unrelated examples. Treat neither as an exhaustive SKU inventory. The sitemap could not be retrieved in the audit. Individual reference products and independent vendor evidence remain a separate review task.

The first batch contains 253 proposed type records across 14 editorial clusters in data/product-type-drafts-2026-12-14.json. A candidate is not proof of a missing DB record, a stocked item or a verified specification. Preserve existing identities; compare aliases and canonical records before publishing. The commercial discovery lead is private draft provenance only; replace it with independent evidence before publication; never create a supplier, brand or promotional link for the reference marketplace.

## Collection crosswalk
| Reference collection grouping | Neutral taxonomy destination |
|---|---|
| Finished inspired perfumes; original branded perfumes | Finished fragrance formats; separate original from independent alternatives |
| Best sellers; new arrivals; preorder | Editorial discovery/filter concepts only; no popularity or availability claims |
| Discovery sets; small evaluation packs; starter kits; bulk packs | Sampling, starter kits and trade formats |
| Hybrid blends; ready-to-bottle perfume juice | Concentrates and finished formats |
| Perfume making; candle making; soap making; reed diffuser making; room/linen fragrance | Manufacturing applications and material cross-links |
| Incense/bakhoor making; hotel diffuser oils; bakhoor compounding oils | Incense, ambient fragrance and concentrates |
| Colours/fixatives/additives | Ingredients and functional materials |
| Tester boxes and roll-on packaging | Packaging and closures |
| Hindi, Silani, Cambodian, Indonesian, Thai and Philippine oud | Agarwood origin and product form; species and provenance are separate fields |
| Attar, 50 ml and 100 ml packaging; 15 mm crimp; bench essentials; travel packaging | Packaging and equipment; sizes and finishes are attributes |

## Content plan
Targets below are proposed article deliverables, not completed or published pages. Each draft receives a distinct definition, type-specific comparison/selection questions, credible sources, and editorial review before indexation. One canonical entity per concept; articles and application pages link to it instead of generating near-identical copies.

| Phase | Topic clusters | Planned original articles | Example questions |
|---|---|---:|---|
| 1 | Concentrates; finished formats; attars | 30 | What is concentrated perfume oil? How do fragrance oil and attar differ? What is ready-to-bottle perfume juice? How do inspired and original fragrances differ? |
| 2 | Oud, incense and resins | 40 | What is Dehn al Oud? How do Hindi and Silani oils differ? What do Muri and Helali cuts mean? What is Boya? How does wet bakhoor differ from muattar? |
| 3 | Botanicals, aroma molecules, solvents and carriers | 40 | Absolute vs essential oil; DPG vs IPM vs TEC; musk classes; how to verify a chemical identity; botanical sourcing and batch variation |
| 4 | Candle, soap and cosmetic inputs | 30 | Soy vs paraffin wax; wick selection; pigment vs dye; clay and botanical powder specifications; test fragrance stability in soap |
| 5 | Packaging, equipment, instruments | 35 | What is FEA 15? Crimp vs screw neck; perfume bottle compatibility; pipette and balance selection; filling, filtration and distillation equipment; what can GC-MS establish? |
| 6 | Manufacturing applications and professional sourcing | 35 | Compare application-specific concentrates; detergent retention tests; room spray clarity; diffuser performance; sampling plans; private-label documentation |
| 7 | Documentation, comparison and global discovery | 30 | SDS vs COA vs IFRA conformity; CITES provenance; what information to request from a supplier; sourcing without claiming local stock; country-specific questions |

Total: 240 supporting article briefs targeted, plus review of 253 type candidates. Do not automatically publish generated stubs or multiply all types across every country. Initial publication sequence: foundational definitions, evidence/selection guides, application-specific comparisons, then genuinely localized sourcing content. Prioritize Arabic and English; translate only reviewed source content, with locale-specific terminology and regulation checked separately. Extend existing country intent data, not a competing route system. Use real country evidence and demand data before assigning priority; these example questions are hypotheses, not measured search volume.

## Required record template
- Canonical title, slug, aliases, type vs ingredient vs commercial product, category and parent; scientific identity if applicable.
- Original concise definition and scope; distinct comparison table with sourced dimensions; relevant applications and limitations.
- Type-specific attributes: CAS/INCI/botanical identity where relevant; extraction, origin and evidence for natural materials; dimensions/neck finish for packaging; function/calibration for equipment; formulation-specific evidence for mixtures.
- Link to existing ingredient identity, glossary, related applications, documentation, testing and reviewed country guides. No unsupported uses, formula claims or universal concentration recommendations.
- Evidence URLs, title, publisher, date/version, retrieval date, reuse rights, reviewer and review date. IFRA conformity is not a general product approval.
- Keep unknown values null/absent. No fake prices, suppliers, results, certificates, origins or inventory.
- Before release, compare with existing canonical records and chemical identity registry; consolidate aliases, retain old URLs with appropriate redirects where necessary.

## Editorial verification
Use primary evidence appropriate to each topic: NIST/PubChem for chemical identity, official IFRA standards for use-category context, EU CosIng for cosmetic ingredient references, CITES for listed agarwood taxa and trade obligations, applicable regulator guidance, manufacturers' own technical drawings/manuals for equipment and packaging, peer-reviewed papers for claims about performance or composition. Validate each source's actual scope and reuse rights. Use multiple independent sources for comparisons where practical. No product-level conclusions from an industry inventory alone.

## Implementation
Run python scripts/import_product_type_drafts.py for a structural check (no DB). Run via the existing isolated migration service with --execute --actor 'Named editor' for draft-only staging after checking the proposed records against existing identities. Exact existing slugs are skipped. Do not auto-publish. The existing record admin, review workflow, record pages and published-record API/sitemap are reused. Publish only after independent evidence is attached and the discovery URL is replaced; the draft lead is not a public reference. Existing DB tables are unchanged. No deployment or import is implied by a Git commit.

For remaining SKU-level discovery, obtain a permitted catalog export or paginated feed with stable identifiers and collection assignments; retain a private source-to-canonical-type crosswalk; deduplicate size, brand and concentration variants; do not copy proprietary descriptions or treat product names as formulas. For each candidate keep mapping state: new, existing, alias, unresolved, or excluded. Record source snapshot date and coverage denominator; reconcile until all retrieved records are mapped. Exact total coverage cannot be certified without complete source export and target DB inventory. 
