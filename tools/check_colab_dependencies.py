"""Valida a árvore do simulador sem exigir um Colab global livre de conflitos."""
from importlib import metadata
from pathlib import Path
import subprocess
import sys

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]


def read_requirements(path):
    """Lê os arquivos planos e fixados deste projeto; constraints são lidas à parte."""
    for raw in path.read_text(encoding='utf-8').splitlines():
        line = raw.split('#', 1)[0].strip()
        if not line or line.startswith('-c '):
            continue
        yield Requirement(line)


def validate(requirements, constraints, lookup=None):
    lookup = lookup or metadata.distribution
    limits = {}
    for requirement in constraints:
        limits.setdefault(canonicalize_name(requirement.name), []).append(requirement)
    pending = [('requirements.txt', requirement) for requirement in requirements
               if requirement.marker is None or requirement.marker.evaluate({'extra': ''})]
    visited, checked, problems = set(), set(), set()
    while pending:
        owner, requirement = pending.pop()
        name = canonicalize_name(requirement.name)
        try:
            installed = lookup(requirement.name)
        except metadata.PackageNotFoundError:
            problems.add(f'{owner}: {requirement} não está instalado')
            continue
        checked.add(name)
        if not requirement.specifier.contains(installed.version, prereleases=True):
            problems.add(f'{owner}: exige {requirement}; instalado {name}=={installed.version}')
        for limit in limits.get(name, []):
            if limit.marker is None or limit.marker.evaluate({'extra': ''}):
                if not limit.specifier.contains(installed.version, prereleases=True):
                    problems.add(f'constraints.txt: exige {limit}; instalado {name}=={installed.version}')
        # Revisitar um pacote apenas se outro consumidor ativou um extra novo.
        for extra in {''} | set(requirement.extras):
            key = (name, extra)
            if key in visited:
                continue
            visited.add(key)
            for raw in installed.requires or []:
                dependency = Requirement(raw)
                if dependency.marker is None or dependency.marker.evaluate({'extra': extra}):
                    pending.append((name, dependency))
    return sorted(problems), sorted(checked)


def main():
    diagnostic = subprocess.run(
        [sys.executable, '-m', 'pip', 'check'], text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    print('Diagnóstico global do ambiente:', flush=True)
    print(diagnostic.stdout, flush=True)
    if diagnostic.returncode not in (0, 1):
        diagnostic.check_returncode()
    problems, checked = validate(
        read_requirements(ROOT / 'requirements.txt'),
        read_requirements(ROOT / 'constraints.txt'),
    )
    if problems:
        print('Dependências incompatíveis do simulador:', flush=True)
        for problem in problems:
            print(f'  - {problem}', flush=True)
        return 1
    if diagnostic.returncode:
        print('AVISO: conflitos globais acima não pertencem à árvore do simulador. '
              'Eles permanecem no ambiente e podem afetar outros recursos do Colab.', flush=True)
    print(f'Dependências do simulador compatíveis: {len(checked)} pacotes verificados.', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
