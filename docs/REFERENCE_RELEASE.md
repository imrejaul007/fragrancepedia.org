# Reference library release, 14 December 2026

## Editorial decisions

The release file covers the 14 originating research drafts only. Each entry is a rewritten, source-linked educational article. The credited review is an AI comparison with public sources. These articles do not claim independent expert signoff. Buyer checklists are editorial questions and carry no test results or product use limits.

Run `python scripts/editorial_release.py` in the isolated Fragrancepedia app to see eligible, changed and held counts. Add `--apply` to edit and publish eligible rows in one transaction, preserving the original import and review revisions. The command checks the source file digest, locks the current data, refuses changed or linked drafts and skips already published versions. A normal software deployment never publishes drafts. Use the standard withdrawal workflow to remove an article.

The separate 12 industry drafts remain private. The two FDA references, Great Britain guidance, India rules, CosIng, ingredient inventory and PubChem API reference each explicitly request a qualified reviewer. The five company entries still need evidence of the legal entity, manufacturing sites, actual purchasing channel and current product capabilities. A corporate division page alone cannot substantiate those details. For MANE, use the [fragrances division](https://www.mane.com/fragrances) as the starting source. Resolve overlap between the IFRA inventory draft and the published educational article before creating a second page.

## Compound references

The curated JSON adds 500 individual chemical identities to the existing 36. Each added record has a CAS number matched to a historical entry in the [2016 IFRA survey list](https://seriouslysensitivetopollution.org/wp-content/uploads/2020/03/2016-ifra-transparency-list-3999-substances.pdf), which covers reported use in 2015. The source page is attached for traceability. Industry use may have changed. This is neither a current approved list nor a manufacturer catalogue.

The identity check on 14 December 2026 matched CAS, molecular formula and full Standard InChIKey against the individual [NIST Chemistry WebBook](https://webbook.nist.gov/chemistry/) entries. Only individual identifiers and selected names are used. No spectrum, measurement table, odor description or safety rating is imported. Group assignments are editorial browsing aids. Some structures fit several classes. Approximate molar mass is computed from elemental counts and [CIAAW abridged atomic weights](https://ciaaw.org/abridged-atomic-weights.htm). Comparisons prefer a shared molecular formula and connectivity block, then a shared group and nearby mass. They are identity comparisons, never substitution recommendations.

The canonical collection is versioned in Git. All 536 entries have individual URLs, JSON responses, identity checks, comparison links and sitemap entries. The collection does not duplicate entries inside the moderated records table. The REST collection supports q and family. MCP search_aroma_compounds accepts q, family and page, using 24 entries per page. Full application tests run with python -m unittest discover -s tests.
