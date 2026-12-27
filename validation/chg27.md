# CHG-27 — Popup de preferências de ofertas adiável

Implementado após aprovação explícita “Sim” em 26/12/2026. Entrada com preferencias_pendentes exibe Home + aviso no smartphone, usando exatamente a mensagem solicitada. Continuar abre o formulário; Ver depois/×/Escape/Voltar apenas fecham. Enquanto a versão for zero, iniciar modalidade reapresenta o aviso antes de consultas de fontes/simulação. Escolha explicitamente salva, inclusive recusa de todas, resolve a pendência; contratos de crédito voluntário e opt-ins de ofertas/Pix permanecem.

## Validação executada

89 testes distintos aprovados no consolidado da regressão afetada/rechecagem, incluindo os oito BDD novos; sem pendências de falha, erro ou pulo. [Resultados por ID](chg27-results.json). Execução inicial: 89 testes em 14 módulos/classes, 88 aprovados, 1 falha(s) e 0 erro(s), em 337.021s. Uma falha de sincronização no ensaio de resposta atrasada foi ajustada para aguardar a captura/liberação HTTP e o fim da continuação. **Rechecagem 8/8 aprovada**, em 33.721s, sem nova alteração de aplicação. [Execução inicial](chg27-initial-results.json) e [rechecagem](chg27-recheck-results.json) separadas. O consolidado não equivale à descoberta histórica integral nem a uma segunda execução completa da seleção.

Windows local; Chromium/Playwright, Uvicorn/TCP e SQLite temporário. Comando dos BDD: `.\.venv\Scripts\python.exe -X utf8 -m unittest tests.test_chg27 -v`. A lista reproduzível da regressão está em `modulos` dos resultados; logs em `artifacts/chg27-suite.log` e `artifacts/chg27-recheck.log`. Testes antigos agora clicam Continuar antes de configurar, enquanto casos de Fluxo inspecionam a entrada real com popup (três chamadas) sem acrescentar uma consulta de preferências inexistente. Reentrada com escolhas salvas continua sem popup.

| BDD | Evidência em `tests/test_chg27.py` |
| --- | --- |
| CA76-01 | Ausência no login, Home ao fundo, mensagem exata, formulário não aberto e fundo local inert. |
| CA76-02 | Continuar sem PUT/preseleção; versão zero até Salvar; confirmação e versão posterior. |
| CA76-03 | Ver depois/×/Escape/Android Voltar sem HTTP/auditoria/alteração do Fluxo ou pendência. |
| CA77-01 | Sete modalidades reapresentam aviso antes das fontes, sem continuidade após adiar. |
| CA77-02 | Recusa explicitamente salva é válida; nova entrada e crédito não confundem recusa com pendência. |
| CA77-03 | Histórico/ferramentas, Pix com saldo, dívidas e Sicoob preservados. |
| CA76/77-04 | Resposta atrasada, falha de consulta, conflito no salvamento, troca de contexto e reset. |
| CA76/77-05 | Seis viewports, popup contido no aparelho, teclado/Tab, fontes e proxy inline/no-store. |

Regressão inclui jornadas de consentimentos, crédito/parcelas, Pix/cartão/recuperação após reload, inicialização sem auditoria, cenários/PDF, arquitetura/manifestos, fontes, JSON adaptativo e histórico. Não foram adicionadas novas APIs ou condições de aprovação financeira.

## Capturas e integridade

Inspecionadas `artifacts/browser/chg27-popup-1920x1080.png` e `chg27-popup-390x550.png`; captura do primeiro acesso em `chg27-first-entry.png`. Popup branco e backdrop somente no aparelho, barra Android acessível, mensagem/ações completas. Viewports 1920×1080, 1366×768, 1024×768, 768×1024, 390×844 e 390×550; alturas menores conservam scroll interno. Fontes gerais preservadas pelos testes de referência anteriores, mensagem em 12px como os textos existentes no smartphone.

[Integridade](chg27-integrity.json): baseline de 241 arquivos e 35 fixtures históricas preservadas; apenas HTML/CSS/JS e documentação da aplicação alterados. Backend Python, banco/DDL, contratos, notebook, dependências, imagens/fontes e Constituição intactos; manifesto CHG-27 incremental. AGENTS.md, material-apoio/ e bancos runtime continuam ignorados. O fechamento não emite PUT nem fabrica evidência regulatória.

[Servidor local](chg27-live.json): http://127.0.0.1:8000 devolve 200/no-store com popup atualizado. Use Ctrl+F5. Para rever o primeiro acesso, use conta sem escolhas salvas ou Resetar Demo (que conserva auditoria anterior).

## Limites

Entrega local; sem commit/push/publicação. Colab/Drive reais e monitores físicos não foram reexecutados; proxy prefixado validado localmente. Consentimentos efetivos continuam nas APIs; o aviso é orientação da interface, não uma exigência universal de aceitar ofertas para obter crédito. Evidências humanas com as áreas permanecem sob a governança existente.
