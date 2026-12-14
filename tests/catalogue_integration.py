import subprocess,json,urllib.request
code="""
from record_ops import clean_record,save_rows,transition
from catalogue import find
slug='ci-only-fragrance'
save_rows([clean_record(dict(slug=slug,kind='fragrances',title='CI profile',summary='CI fixture, not real product',source_url='https://example.org',source_title='Fixture',country_code='AE',public_data={'applications':'candles, diffusers','fragrance_family':'woody','notes':'CI only','carrier':'unknown'}))],'ci')
assert not find(family='woody')
transition(slug,'ci-reviewer','publish')
assert find(application='candles',family='woody',country='AE')[0]['slug']==slug
assert not find(application='soap')
transition(slug,'ci-reviewer','withdraw')
assert not find(family='woody')
"""
subprocess.run(["docker","compose","run","--rm","-T","migrate","python","-c",code],check=True)
with urllib.request.urlopen("http://127.0.0.1:18372/api/v1/fragrances") as r:assert json.load(r)["records"]==[]
print("Catalogue draft, filtering and withdrawal checks passed")
