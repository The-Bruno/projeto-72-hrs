"""Testes estruturais da arquitetura modular app/modalidades/ (CHG-54)."""
from pathlib import Path
from app.modalidades import MODULES, saque_fgts


def test_ca148_ca149_modular_modalidades_and_dev_guide():
    expected_codes = {
        'SAQUE_FGTS',
        'ANTECIPACAO_CREDITO',
        'EMPRESTIMO_CLT',
        'CONSIGNADO',
        'CREDITO_PESSOAL',
        'FINANCIAMENTO_VEICULOS_BENS',
        'CREDITO_IMOBILIARIO',
        'RENEGOCIACAO',
    }
    assert {mod.CODIGO for mod in MODULES} == expected_codes
    for mod in MODULES:
        assert callable(mod.build_router)
        assert isinstance(mod.NOME, str) and mod.NOME
    assert Path('app/modalidades/_template.py').exists()
    assert Path('app/modalidades/saque_fgts.py').exists()
    assert callable(saque_fgts.calculate_saque_fgts)

    guide = Path('docs/guia-devs-modalidades.md').read_text(encoding='utf-8')
    for token in ('Dev 1', 'Dev 2', 'Dev 3', 'saque_fgts.py', '_template.py', 'painel-dividas', 'pytest'):
        assert token in guide
