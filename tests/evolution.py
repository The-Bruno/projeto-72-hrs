"""Sobreposições aprovadas: nunca substituir a referência histórica integral."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def load(name):return json.loads((ROOT/'tests/fixtures'/name).read_text(encoding='utf-8'))
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def apply_openapi(expected):
    delta=load('openapi-chg23-overlay.json')
    for category,target in (('paths',expected['paths']),('schemas',expected['components']['schemas'])):
        for key,sha in delta['before'][category].items():
            assert digest(target[key])==sha, 'Baseline OpenAPI divergente: '+key
        target.update(delta[category])
    delta=load('openapi-chg28-overlay.json')
    for category,target in (('paths',expected['paths']),('schemas',expected['components']['schemas'])):
        for key,sha in delta['before'][category].items():
            assert digest(target[key])==sha, 'Baseline CHG-28 divergente: '+key
        target.update(delta[category])


def expected_ddl():
    legacy=load('ddl-chg05.json');delta=load('ddl-chg23-overlay.json')
    result={r['type']+':'+r['name']:r for r in legacy}
    for key,sha in delta['before'].items():assert digest(result[key])==sha,'Baseline DDL divergente: '+key
    for key in delta['removed']:result.pop(key)
    for value in delta['upsert']:result[value['type']+':'+value['name']]=value
    delta=load('ddl-chg28-overlay.json')
    for value in delta['upsert']:
        assert value['type']+':'+value['name'] not in result
        result[value['type']+':'+value['name']]=value
    return sorted(result.values(),key=lambda r:(r['type'],r['name']))
