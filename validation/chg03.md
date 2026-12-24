# CHG-03 — redesign validado localmente

Data: 24/12/2026. Incremento [CHG-03](../sdd/changes/CHG-03-redesign-novo-layout.md) aprovado explicitamente pelo usuário com “sim, aprovo” antes do código. RF-31/CA-31 e T-48…T-54.

## Resultado

**68 testes aprovados, zero falhas, zero erros e zero pulos em 157,28s.** Suíte integral com FastAPI real, SQLite temporário e Chromium; inclui os 63 testes anteriores e cinco testes incrementais do redesign. Comando executado:

```powershell
.venv/Scripts/python.exe -m pytest -q -o cache_dir=artifacts/pytest-cache-chg03 --junitxml=artifacts/chg03-acceptance.xml
```

O diretório de cache foi direcionado a `artifacts/` porque o cache antigo tinha restrição de escrita no Windows. Dois avisos de depreciação de bibliotecas (Starlette/AnyIO e openapi-spec-validator) não produziram falhas. `node --check app/static/app.js` e revisão de diff sem erros também concluídos.

## Comparação visual

Referência privada inspecionada em 1585×992. A implementação reproduz cabeçalho azul, logo branco/divisor verde, três cards, ícones de contorno, paleta dos JSONs, ofertas 3+2, stack, histórico e timeline vertical. A moldura macOS e a seta antiga foram retiradas, incluindo dependências JavaScript do conector.

| Região | Medida renderizada em 1585×992 (x, y, largura, altura) | Alvo do CHG |
| --- | --- | --- |
| Cabeçalho | 0; 0; 1585; 60 | 0; 0; 1585; 60 |
| Simulador | 20; 78; 368,50; 866 | 20; 78; 369; 866 |
| Raio-X | 400,50; 78; 787,97; 866 | 400; 78; 789; 866 |
| Fluxo | 1200,47; 78; 364,52; 866 | 1201; 78; 365; 866 |
| Smartphone | 58,25; 145; 300; 624 | 58; 145; 301; 624 |

Bordas principais ficaram dentro de 8px e telefone dentro de 12px dos alvos. Renderizações inspecionadas visualmente em **1920×1080, 1585×992, 1440×900, 1280×720 e 390×844**. Nas larguras menores há empilhamento e rolagem vertical da página; não há transbordamento horizontal. Conteúdo JSON extenso continua rolável e pode ser ampliado sem truncamento.

Diferenças intencionais da imagem: controles de documentação/ampliação aprovados no CHG-02 permanecem; Nunito licenciada aproxima a tipografia sem afirmar identidade da fonte; dados, duração, correlação e estados são dinâmicos; texto extenso pode quebrar linhas. Contrastes, foco e alvos do telefone têm prioridade sobre encaixe forçado. O painel de fluxo HTTP pode rolar para alcançar fontes, motor e auditoria; o caminho local usa oito blocos e rodapé sem requisição HTTP. A ocultação manual continua sendo respeitada até a próxima interação.

Screenshots e geometria ficam localmente em `artifacts/browser/chg03-*.png` e `chg03-geometry.json`, ignorados. Contêm somente a demonstração com dados sintéticos. O PNG de referência não foi copiado para assets ou repositório.

## Rastreabilidade dos BDD

| Critérios | Evidência automatizada |
| --- | --- |
| CHG03-CA-01/02 | `test_chg03_ca01_ca02_geometry_and_header`: dimensões, logo, títulos, ausência da moldura/conector e Ferramentas clicável. |
| CHG03-CA-03/05 | `test_chg03_ca03_ca05_offer_buttons_and_history`: cinco modalidades, negativas 403 sem notificação e restauração de request/response/correlação do histórico. Oferta permitida e revogada também passam na regressão HTTP/browser anterior. |
| CHG03-CA-04/06 | `test_chg03_ca04_ca06_real_timeline_and_states`: oito blocos locais, estados não aplicáveis, consulta Gold real, crédito negado, ícones/status e response real. Regressão CHG-01 cobre ocultação/reabertura e histórico externo. |
| CHG03-CA-07/08 | `test_chg03_ca07_ca08_responsive_json_and_keyboard`: cinco resoluções, overflow, telefone, alvos, JSON completo, foco/Escape/restauração e documentação contextual. Nove testes CHG-02 também aprovados, cobrindo conteúdo extenso, erros, templates, snapshots e segurança. |
| CHG03-CA-09 | `test_chg03_ca09_inline_font_assets_under_proxy`: HTML no-store, fonte em data URI, ausência de referência privada e requisições sob prefixo simulado de proxy. |
| CHG03-CA-10 | Suíte completa de 68 testes, inspeção visual, relatório e revisão de privacidade; limites de confirmação real abaixo. |

## Privacidade, compatibilidade e limites

`AGENTS.md`, `material-apoio/novo-layout.png` e screenshots gerados continuam ignorados; não há arquivos de `material-apoio/` ou `AGENTS.md` rastreados. Somente os cinco ativos de imagem limpos existentes são reutilizados. Fonte Nunito distribuída com licença SIL OFL completa e SHA-256 em `app/static/VENDOR.md`; fonte e SVGs são inline, sem novas requisições a CDN no navegador.

Não houve alteração de regras, seeds, SQLite, contratos de negócio ou OpenAPI. A pequena alteração em GET / embute a fonte no CSS. A Constituição conserva o hash `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`.

Este incremento foi validado **localmente** e sob prefixo simulado de proxy; a confirmação desta versão no Colab real permanece pendente. Os resultados históricos do Colab no relatório principal pertencem à versão anterior. Para carregar a atualização: abrir o notebook do repositório, reiniciar a sessão de execução e executar as quatro células principais; conferir o commit impresso na primeira e abrir a janela na quarta. Drive real e evidências EV-01…EV-06 continuam pendentes. Não se declara aceite de áreas ou conformidade de produção.

Publicação confirmada em 24/12/2026: push normal de `02399c5` até `ab3b954` em `origin/main`, remoto `https://github.com/jorgyan-lab/desafio-72-hrs-v2.git`. SDD: `c24549f` e `5f26e33`; implementação visual: `9023cb4`; testes: `0152b83`; evidências: `ab3b954`. Nenhum arquivo privado ou banco foi publicado. Este registro de confirmação é documental e não altera o código testado.
