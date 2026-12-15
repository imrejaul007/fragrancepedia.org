# Internationalization
English is the source edition. 17 additional language editions: Arabic, French, German, Spanish, Portuguese, Italian, Polish, Russian, Hindi, Chinese, Japanese, Turkish, Indonesian, Urdu, Bengali, Swahili and Hausa.
Use `docker compose run --rm -v /secure/fr.json:/tmp/fr.json:ro migrate python localization.py draft RECORD-SLUG fr --actor "Translator" --file /tmp/fr.json` with JSON title, summary, body. A distinct qualified reviewer must publish using `localization.py publish RECORD-SLUG fr --actor "Reviewer"`. Withdraw with corresponding command. Any change to the source timestamp invalidates its previous translations until revised and reviewed. Published editions have reciprocal hreflang, self-canonical URL, language metadata and RTL where appropriate; chunked translation sitemaps. Unreviewed and stale content is never public. This release provides localized articles, not fully localized navigation, forms or country-specific regulatory research. No automatic mass translation or doorway pages.

## Supplier checklist

Run `python scripts/stage_checklist.py` for offline validation. The 17 drafts in
`data/supplier-checklist-translations.json` are machine-assisted and await language review.
After editorial approval and publication of the exact English source, the operator can run
`docker compose run --rm -T migrate python scripts/stage_checklist.py --stage-as "Named operator"`.
This requires an unchanged English text and source citation, and skips every existing locale
including withdrawn and published versions. Have a separate fluent reviewer check the source,
meaning, terminology and regional suitability before using the publication workflow above.
