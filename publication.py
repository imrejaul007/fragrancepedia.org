"""Visible editorial provenance. Revision dates are maintained, never inferred from request time."""
import os
import re
from html import escape
from urllib.parse import urlencode

PAIRS = (
    ("1-octanol", "2-octanol", "A quotation that says only ‘octanol’ leaves the position of the alcohol group unresolved. Ask for the number before comparing prices."),
    ("2-heptanone", "3-heptanone", "A formula match cannot resolve the position of the ketone. Copy the locant from the specification when matching a drum label."),
    ("alpha-pinene", "beta-pinene", "If a spreadsheet dropped the Greek prefix from pinene, retrieve the full identifier from the original certificate. Do not infer the prefix from a scent description."),
    ("alpha-terpinene", "gamma-terpinene", "Check the prefix on both the invoice and certificate. A search result for terpinene alone can include several distinct identities."),
    ("alpha-ionone", "gamma-ionone", "If the quotation specifies one ionone and the sample lists only ‘ionone’, ask whether the sample is a single isomer or a mixture before accepting a substitution."),
)
EXAMPLES = {slug:(other,note) for a,b,note in PAIRS for slug,other in [(a,b),(b,a)]}
REVISED = {"/guides/what-is-ifra":"2026-12-15", "/guides/oud-and-agarwood":"2026-12-15", "/guides/white-musk":"2026-12-15",
           **{"/materials/"+slug:"2026-12-15" for slug in EXAMPLES}}


def note(path):
    if not path.startswith(("/materials/","/guides/","/glossary/","/sourcing/")) or path in ("/materials/check","/materials/compare"):
        return ""
    revision = REVISED.get(path)
    date = f' Updated <time datetime="{revision}">{revision}</time>.' if revision else ""
    return ('<aside class="provenance"><strong>Editorial status</strong><p>Fragrancepedia reference material. '
            'Independent technical review has not been recorded for this page.'+date+'</p>'
            '<a href="/editorial">How sources are assessed</a> · <a href="/corrections">Report a correction</a></aside>')


def policy_details(key, enabled):
    if key == "corrections":
        params = urlencode({"title":"Reference correction — ", "body":"Public page URL\n\nClaim to check\n\nSuggested correction\n\nPublic supporting source\n"})
        text = ('<h2>Report an error in a public reference</h2>'
                '<p>Include the page URL, the exact wording, the proposed correction and a public source. '
                'Use a GitHub account to open a public issue and keep the issue number to track replies.</p>'
                '<p><strong>Public reports are visible to everyone.</strong> Never include personal data, private documents, business contacts or confidential removal requests.</p>'
                f'<p><a href="https://github.com/imrejaul007/fragrancepedia.org/issues/new?{escape(params)}">Open a public correction on GitHub</a></p>'
                '<p>Reports need editorial review before changes appear. There is no guaranteed turnaround time.</p>')
        if enabled:
            text += '<p><a href="/submit">Send a private correction or removal request</a></p>'
        else:
            text += '<p>Private submissions are currently closed.</p>'
        return text
    if key == "transparency":
        info = [("Operating entity","FP_OPERATOR_NAME"), ("Commercial relationships","FP_AFFILIATIONS"),
                ("Funding","FP_FUNDING_DISCLOSURE"), ("Editorial responsibility","FP_EDITORIAL_LEAD")]
        pending=[label for label,var in info if not os.getenv(var,"").strip()]
        summary=(str(len(pending))+" of 4 disclosures pending" if pending else "All four statements supplied. Independent verification remains separate.")
        return ('<h2>Disclosure register</h2><p>'+summary+'</p><p>Sources are checked against named references. An AI source check cannot confirm supplier independence, ownership or funding. See <a href="/sources">source notes</a> and the <a href="/editorial">editorial policy</a>.</p><dl>'+''.join(
            f'<dt>{name}</dt><dd>{escape(os.getenv(var,"").strip() or "Disclosure pending")}</dd>'
            for name,var in info)+'</dl><h2>Conflicts and appeals</h2><p>A reviewer with a commercial interest must step aside. '
            'Affiliated profiles require disclosure and independent review. A listing is not an endorsement. '
            '<a href="/corrections">Challenge a public claim</a> with its URL and evidence.</p>')
    if key == "editorial":
        return ('<h2>How to read a reference</h2><p>A source link lets readers inspect the supporting claim. '
                'An AI source review is an automated check. It does not establish human expertise, supplier quality or laboratory performance.</p>'
                '<p>Reference guides and glossary entries identify their sources separately from reviewed database records. '
                'Material identity pages compare public identifiers. Verify the particular batch with its supplier.</p>'
                '<p><a href="/corrections">Corrections</a> · <a href="/transparency">Conflicts and funding</a></p>')
    return ""


def excerpt(text):
    normalized = " ".join(text.split())
    if len(normalized) <= 160:
        return normalized
    first = re.split(r"(?<=[.!?])\s+", normalized, maxsplit=1)[0]
    if 48 <= len(first) <= 160:
        return first
    return normalized[:159].rsplit(" ",1)[0].rstrip(",.:;") + "…"
