SECTIONS = {
 "encyclopedia":("Encyclopedia","Definitions, fragrance science and practical knowledge"),
 "suppliers":("Supplier directory","Browse fragrance oil catalogues and identify the seller before requesting samples or wholesale terms."),
 "buyers":("Buyer directory","Discover consenting business buyers"),
 "manufacturers":("Manufacturers","Explore fragrance companies, their published capabilities and documented business locations."),
 "brands":("Brand encyclopedia","Company ownership and brand identity"),
 "ingredients":("Ingredients","Natural materials and aroma compounds"),
 "chemicals":("Chemical reference","Chemical identities and source data"),
 "applications":("Applications","Perfumery, candles, soaps and more"),
 "research":("Fragrance oil research center","Worked examples, research methods and evidence for sourcing, sample testing and trade analysis."),
 "documentation":("Documentation","SDS, IFRA conformity, COA and TDS"),
 "regulations":("Regulations","Jurisdiction-specific guidance"),
 "testing":("Testing","Quality and application performance methods"),
 "reviews":("Reviews","Genuine, moderated customer experiences"),
 "rankings":("Rankings","Evidence-based comparison, never paid placement"),
 "market-intelligence":("Market intelligence","Demand, imports and trade"),
 "price-index":("Price index","Comparable observed wholesale prices"),
 "countries":("Country directory","Global market knowledge"),
 "trade":("Trade exchange","Sourcing requirements and matching"),
 "academy":("Academy","Professional education"),
 "news":("Industry news","Verified developments"),
 "datasets":("Open data","Documented, reusable datasets"),
 "fragrances":("Fragrance oil catalogue","Source-reviewed commercial mixtures and fragrance profiles"),
 "laboratories":("Testing laboratories","Reviewed laboratory identities and documented scopes"),
 "equipment":("Perfumery equipment","Sourcing and technical reference for equipment"),
 "packaging":("Packaging","Containers, closures and compatibility evidence")
}
import json
from pathlib import Path

SOURCE_REVIEW = json.loads((Path(__file__).parent / "data" / "source-review.json").read_text(encoding="utf-8"))
SOURCES = [(r["title"], r.get("tutorial", r["reference"]), r["scope"]) for r in SOURCE_REVIEW["records"]] + [
 ("PubChem PUG REST","https://pubchem.ncbi.nlm.nih.gov/pug_rest/PUG_REST.html","Chemical data retrieval; review original contributor provenance and rights."),
 ("IFRA Standards","https://ifrafragrance.org/initiatives-positions/safe-use-fragrance-science/ifra-standards","Primary industry standards. Consult current amendments and applicable law."),
 ("IFRA conformity certificates","https://ifrafragrance.org/initiatives-positions/safe-use-fragrance-science/ifra-standards/certification-of-ifra-standards","A mixture supplier issues a conformity certificate for intended uses; it does not replace a safety assessment."),
 ("PubChem data sources","https://pubchem.ncbi.nlm.nih.gov/docs/data-sources","Chemical information with contributor-level provenance and reuse conditions.")
]
POLICIES = {
 "about":("About Fragrancepedia","Fragrancepedia is a free reference project for fragrance oil buyers, formulators and researchers. Formal nonprofit registration and independent governance remain unconfirmed."),
 "editorial":("Editorial and evidence policy","Every published database record requires a source, named reviewer and review date. Supplier claims must not be represented as independent tests. Unverified records are not public. Corrections and withdrawals must preserve revision history."),
 "transparency":("Funding and conflicts of interest","The founding initiative is affiliated with commercial fragrance businesses. A full ownership and funding disclosure and independent review arrangements are required before comparative rankings are published. Payments must not determine ranking or verification."),
 "privacy":("Privacy","Public buyer listings require explicit publication consent. Private contacts, transaction proof and sourcing requests are not exposed by the public API. Private submissions are enabled only once an official privacy and contact process is configured. Do not include personal data in public records."),
 "corrections":("Corrections","Help correct a public reference. Editors must keep the prior record and document the reason for a change."),
 "methodology":("Methodology","Compare suppliers by application-specific evidence, sample methods, documentation, transparent origins and commercial terms. Insufficient evidence means no rank. Rankings remain unpublished until independent governance and an approved methodology are in place.")
}
