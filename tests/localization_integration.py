import subprocess
code="""
from record_ops import clean_record,save_rows,transition
from localization import save,publish,available
from server import db
save_rows([clean_record(dict(slug='ci-language-record',kind='encyclopedia',title='CI language',summary='CI only',source_url='https://example.org',source_title='Fixture'))],'ci')
transition('ci-language-record','ci-reviewer','publish')
with db() as c:id=c.execute("SELECT id FROM records WHERE slug='ci-language-record'").fetchone()['id']
save('ci-language-record','fr',dict(title='CI français',summary='CI seulement',body='Texte de test'),'ci-translator')
assert available(id)==[]
try:publish('ci-language-record','fr','ci-translator');raise AssertionError('self-review allowed')
except ValueError:pass
publish('ci-language-record','fr','ci-reviewer')
assert available(id)==['fr']
transition('ci-language-record','ci-reviewer','withdraw')
assert available(id)==[]
print('Translation review and withdrawal gates passed')
"""
subprocess.run(["docker","compose","run","--rm","-T","migrate","python","-c",code],check=True)
