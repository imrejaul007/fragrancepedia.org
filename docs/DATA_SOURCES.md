# Scientific and international trade data
Official integration references: PubChem PUG REST https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest and UN Comtrade API https://comtrade.un.org/en/api-docs. PubChem contributor rights https://pubchem.ncbi.nlm.nih.gov/docs/data-sources. Preview trade API is rate-limited and does not constitute full licensed bulk coverage. Check actual source reuse terms before redistribution.
Operator commands via migration service:
- python data_sources.py pubchem CID --actor NAME --terms "Reviewed terms" (creates private snapshot and draft chemical record).
- python data_sources.py comtrade REPORTER_M49 YEAR M --classification H6 --actor NAME --terms "Reviewed terms" (private annual world-partner HS330290 snapshot; M imports, X exports).
- python data_sources.py approve-trade BATCH_ID --reviewer OTHER_NAME --methodology "Scope and quality review" --rights "Documented redistribution permission" (separate reviewer).
- python data_sources.py withdraw-trade ROW_ID.
No external datasets were fetched in development. Operator must inspect flags, dimensions, classification and revisions, source rights, coverage and completeness; never treat HS330290 as fragrance oil retail revenue or a precise market-size proxy. Public view serves approved rows only. No API keys embedded.
