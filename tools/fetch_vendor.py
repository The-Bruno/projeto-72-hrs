"""Obtém a distribuição MIT de Chart.js na preparação do ambiente, não no navegador."""
from pathlib import Path
from urllib.request import urlopen

URL='https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.js'


def install():
    destination=Path(__file__).resolve().parents[1]/'app/static/vendor/chartjs/chart.umd.js'
    if destination.exists():
        return
    destination.parent.mkdir(parents=True,exist_ok=True)
    with urlopen(URL,timeout=60) as response:
        data=response.read()
    if len(data)<100000 or b'Chart.js' not in data[:2000]:
        raise RuntimeError('Distribuição Chart.js inválida')
    destination.write_bytes(data)


if __name__=='__main__':
    install()
