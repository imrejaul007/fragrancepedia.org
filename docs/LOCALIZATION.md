# Internationalization
English is the source edition. 17 additional language editions: Arabic, French, German, Spanish, Portuguese, Italian, Polish, Russian, Hindi, Chinese, Japanese, Turkish, Indonesian, Urdu, Bengali, Swahili and Hausa.
Use `docker compose run --rm -v /secure/fr.json:/tmp/fr.json:ro migrate python localization.py draft RECORD-SLUG fr --actor "Translator" --file /tmp/fr.json` with JSON title, summary, body. A distinct qualified reviewer must publish using `localization.py publish RECORD-SLUG fr --actor "Reviewer"`. Withdraw with corresponding command. Any change to the source timestamp invalidates its previous translations until revised and reviewed. Published editions have reciprocal hreflang, self-canonical URL, language metadata and RTL where appropriate; chunked translation sitemaps. Unreviewed and stale content is never public. Each translated article and language directory includes localized navigation, attribution, source labels and paging. Links back to the main English library, correction form and language index identify the destination language. The rest of the interface and regulatory research remain in English. No automatic mass translation or doorway pages.

## Supplier checklist

Run `python scripts/stage_checklist.py` for offline validation. The 17 drafts in
`data/supplier-checklist-translations.json` are machine-assisted and await language review.
After editorial approval and publication of the exact English source, the operator can run
`docker compose run --rm -T migrate python scripts/stage_checklist.py --stage-as "Named operator"`.
This requires an unchanged English text and source citation, and skips every existing locale
including withdrawn and published versions. Have a separate fluent reviewer check the source,
meaning, terminology and regional suitability before using the publication workflow above.

## 17 December verification

The English supplier checklist and all 17 translations were compared for the three
sections on seller identity, the scope of conformity documents and quotation terms.
The independent review requirement remains open. The automated suite checks that
all 17 editions are available only after simulated review in the disposable database.
It checks direction, return links, hreflang, sitemap entries and withdrawal.
No simulated identity or approval is valid in production.

The seven technical source checks in `data/source-review.json` bind the reviewed
source URL and exact draft digest to the public reference directory. The register
does not publish regulatory or scientific drafts. A changed draft requires a fresh
source check and qualified sign-off before release.
