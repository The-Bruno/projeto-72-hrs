"""Placar do desafio: roda os testes de aceite e mostra, por squad, o que está pronto, pendente ou errado."""
import re
import sys
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
NOMES = {1: 'Consentimento', 2: 'Perfil do cliente', 3: 'Painel de Dívidas', 4: 'Ofertas', 5: 'Contratos e Pix'}


class Coleta:
    def __init__(self):
        self.placar = defaultdict(lambda: {'passed': 0, 'skipped': 0, 'failed': 0})
        self.motivos = defaultdict(set)

    def pytest_runtest_logreport(self, report):
        achado = re.search(r'test_squad(\d)', report.nodeid)
        if not achado or (report.when != 'call' and report.outcome == 'passed'):
            return
        squad = int(achado.group(1))
        self.placar[squad][report.outcome] += 1
        if report.outcome == 'skipped':
            self.motivos[squad].add(re.sub(r'^Skipped: Squad \d: ', '', report.longrepr[2]))
        elif report.outcome == 'failed':
            self.motivos[squad].add('erro em ' + report.nodeid.split('::')[-1])


def main():
    coleta = Coleta()
    codigo = pytest.main([str(ROOT / 'tests/aceite'), '-p', 'no:terminal', '--rootdir', str(ROOT)], plugins=[coleta])
    print('PLACAR DOS SQUADS (só o que ainda precisa ser feito)\n')
    for squad, nome in NOMES.items():
        p = coleta.placar[squad]
        total = sum(p.values())
        print(f"Squad {squad} · {nome}: {p['passed']} de {total} testes prontos" + (f", {p['failed']} com erro" if p['failed'] else ''))
        for motivo in sorted(coleta.motivos[squad]):
            print(f'   - {motivo}')
    return 1 if codigo not in (0, 5) else 0


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    sys.exit(main())
