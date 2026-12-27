# CHG-14 — remoção do Rastro da Stack

Validação local em 26/12/2026. Escopo aprovado por “remova”, após proposta concreta, registrado no SDD antes do código.

Removidos a seção HTML, quatro atualizações JavaScript dos cards e 22 regras CSS exclusivas, incluindo responsividade. O histórico de navegação `state.stack` permanece. Sem alteração de backend, banco, política financeira, contratos ou notebook.

## Evidências

- `node --check app/static/js/app.js`: aprovado.
- `pytest tests/test_chg03.py tests/test_chg06.py tests/test_chg10.py -q -o cache_dir=artifacts/pytest-cache --junitxml=artifacts/chg14-tests.xml`: **14 aprovados**, 54,53s. Cobertura de chamadas reais, Painel, simulação negativa, histórico, renderização inline, hashes incrementais, JSON ampliado e medidas em cinco viewports.
- `python -m artifacts.chg14_inspect`: **12 aprovados**, 85,676s (11 testes existentes de navegador e uma inspeção específica). Sem erros JavaScript. Inclui consentimentos, Pix, empréstimos, Sicoob, ferramentas, navegação, fluxo e responsividade.
- Comparação visual temporária com a seção e os estilos anteriores no mesmo navegador, viewport 1585×992: área do JSON Response de **278px para403px (+125px)**. Fonte12px, celular300×624 e painel Raio-X787,97×866 preservados. Medições em `artifacts/chg14-measurements.json`.
- Captura `artifacts/browser/chg14-without-stack.png` inspecionada visualmente: Response ampliado, histórico/correlação acessíveis e três painéis preservados.
- Constituição SHA256 preservado: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`.

São **26 verificações aprovadas** nas duas execuções; não foi repetida a suíte integral do backend. Nenhum commit/push. Não foi feita uma execução em runtime Google Colab nesta alteração; a renderização inline/no-store foi validada localmente. O resumo da interação no Fluxo permanece, pois sua remoção não foi solicitada neste CHG.
