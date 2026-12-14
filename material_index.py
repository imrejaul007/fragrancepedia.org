"""Identity data and computed comparisons, independent of the commercial catalogue."""
import json
import re
from pathlib import Path

# CIAAW abridged atomic weights, scaled by 1000.
WEIGHTS = {'C':12011,'H':1008,'N':14007,'O':15999}
WEIGHTS_URL = 'https://ciaaw.org/abridged-atomic-weights.htm'
SURVEY = ('https://seriouslysensitivetopollution.org/wp-content/uploads/2020/03/'
          '2016-ifra-transparency-list-3999-substances.pdf')
NIST = 'https://webbook.nist.gov/cgi/cbook.cgi?ID='
CLASSES = {
    "Ester":"Check both parts of the ester name. Similar endings can hide a different alcohol or acid portion.",
    "Lactone":"For a lactone, check ring size as well as carbon count. Preserve Greek letters and locants on the specification.",
    "Alcohol":"Look for the position of the hydroxyl group and any stereochemical prefixes in the full chemical name.",
    "Aldehyde":"Check the carbon chain or ring and any double-bond positions. An aldehyde trade label may omit these details.",
    "Ketone":"Check the position of the carbonyl group before combining records. An identical number of carbons alone is insufficient.",
    "Hydrocarbon":"Check ring structure, bond positions and stereochemical prefixes. A molecular formula lists the atoms without specifying their arrangement.",
    "Ether":"Check the groups joined through oxygen and whether the oxygen sits in a ring.",
    "Phenol":"Keep the positions of groups on the aromatic ring when transcribing a name from a specification.",
    "Oxygen heterocycle":"Compare the oxygen-containing ring and the locations of its substituents against the structure drawing.",
    "Acetal":"Distinguish the acetal from the carbonyl compound named in its description.",
    "Nitrogen compound":"Keep the full name of the nitrogen-containing ring and the location of its substituents.",
}

def composition(formula):
    if not re.fullmatch(r'C\d*H\d*(?:N\d*)?(?:O\d*)?',formula):
        raise ValueError('Unsupported formula')
    return {atom:int(n or 1) for atom,n in re.findall(r'([CHNO])(\d*)',formula)}

def compare_note(a,b):
    if a['formula']==b['formula']:
        if a['inchikey'][:14] == b['inchikey'][:14]:
            return (f"{a['name']} and {b['name']} have the same formula and the same first InChIKey block "
                    f"({a['inchikey'][:14]}). Their full keys differ. Keep any stereochemical details when "
                    f"checking CAS {a['cas']} against {b['cas']}.")
        return (f"{a['name']} and {b['name']} both have formula {a['formula']} and a calculated molar mass "
                f"of {a['molar_mass_g_mol']:.3f} g/mol. The first blocks of the structure keys differ "
                f"({a['inchikey'][:14]} versus {b['inchikey'][:14]}). Compare the structures before accepting a name match.")
    diff = a['molar_mass_g_mol'] - b['molar_mass_g_mol']
    return (f"{a['name']} ({a['formula']}) and {b['name']} ({b['formula']}) differ in elemental composition. "
            f"The difference between their calculated molar masses is {abs(diff):.3f} g/mol. "
            f"Check that the specification lists {a['cas']} for {a['name']}.")

def nearest(a,records):
    def rank(b):
        return (a['formula']!=b['formula'],a['inchikey'][:14]!=b['inchikey'][:14],
                a['chemical_class']!=b['chemical_class'],
                abs(a['molar_mass_g_mol']-b['molar_mass_g_mol']),b['slug'])
    return min((b for b in records if a!=b),key=rank)

def expand(data,site):
    rows=json.loads(Path(__file__).with_name('data').joinpath('identities.json').read_text())
    for row in rows:
        slug=row['slug']
        if slug in data or not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',slug):
            raise ValueError('Invalid material slug')
        row.update(url=site+'/materials/'+slug, source='NIST Chemistry WebBook, SRD 69',
                   source_url=NIST+row['cas'],survey_url=SURVEY+'#page='+str(row['survey_page']))
        data[slug]=row
    for row in data.values():
        row['atoms']=composition(row['formula'])
        row['molar_mass_g_mol']=sum(WEIGHTS[k]*v for k,v in row['atoms'].items())/1000
        row['mass_reference']=WEIGHTS_URL
    for row in rows:
        other=nearest(row,data.values())
        row.update(compare_with=other['slug'],note=compare_note(row,other))
    return dict(sorted(data.items(),key=lambda pair:pair[0]))
