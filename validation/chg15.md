# CHG-15 — remoção do resumo da interação

Validação local em 26/12/2026. Aprovação explícita “Remova”, após recomendação concreta; SDD sincronizado antes do código.

Removidos o bloco `.flow-context`, seis atribuições JavaScript aos elementos internos e sete regras CSS exclusivas. Preservados o estado `flowContext`, os identificadores técnicos, os cards HTTP e o isolamento de ferramentas/histórico. Não houve mudança de backend, tabelas, contratos, notebook ou Constituição.

## Verificações

- `node --check app/static/js/app.js`: aprovado.
- Busca em templates/CSS/JS: nenhuma referência a `flow-context` ou `flow-correlation` restante.
- **36 testes aprovados em192,58s**, sem falhas, na execução abaixo. Resultado JUnit: `artifacts/chg15-tests.xml`.
- Captura de uma cadeia real com simulação recusada em HTTP200 inspecionada visualmente: cards, endpoint, JSON e histórico presentes; bloco azul ausente. Cópia em `artifacts/browser/chg15-without-interaction-summary.png`.
- Comparação independente das medidas/fontes em cinco viewports pelo teste CHG-10 aprovada. Testes de navegador não registraram erros JavaScript.
- Constituição SHA256 preservado: `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_chg03.py tests/test_chg04.py tests/test_chg05.py tests/test_chg09.py tests/test_chg10.py tests/test_chg12.py::FluxoHTTPBrowser tests/test_chg06.py::ModularArchitecture::test_chg06_ca05_ca07_assets_remain_identical_and_inline tests/test_browser.py::BrowserAcceptance::test_chg01_ca03_internal_api_flow_and_local_form_choice -q -o cache_dir=artifacts/pytest-cache --junitxml=artifacts/chg15-tests.xml
```

Cobertura: renderização inicial/local/HTTP, falha de consulta do trace sem inventar cards, Painel e decisão negativa, cadência/hierarquia, inspeção e histórico, ferramentas e erros, reset e respostas tardias, geometria/teclado/responsividade, metadados da interação e recursos inline/no-store sob prefixo de proxy. Referências antigas atualizadas para observar a identidade real da interação e a ausência do bloco removido; manifestos históricos de assets preservados.

Limites: execução local, sem runtime Google Colab e sem repetir a suíte integral do backend. Sem commit ou push nesta entrega.
