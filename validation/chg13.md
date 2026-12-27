# CHG-13 — evidências locais

Escopo aprovado explicitamente em25/12/2026 antes da implementação. Ferramenta
de13 cenários, prévia SVG e PDF vetorial A3 paisagem. Entrega local; sem commit/push.

## Evidências já obtidas

- `artifacts/chg13-targeted.xml`:12 BDD aprovados em26,87s, sem falhas/erros/pulos.
- `artifacts/chg13-pdf/geometria.json`:64 páginas A3 paisagem, textos≥11pt,
  sem texto fora da página nem sobreposição de caixas de texto, verificados com PyMuPDF.
- PDF extraído com pypdf: fonte TrueType incorporada, sem imagens rasterizadas;
  mesmas primitivas/textos da prévia. Renderização de todas as64 páginas com Poppler.
- Chromium real com Uvicorn/TCP, sob `/prefix/`: seleção de todos, zoom/paginação,
  teclado/Escape/foco, download correto e recuperação de erro503.
- Snapshot de todas as tabelas exceto trace diagnóstico permaneceu igual após
  prévias/PDFs; nenhum contrato/Pix/preferência/notificação/evidência nova.
- Recibo educacional verdadeiro, dentro da mesma execução, recusado como financeiro403.
- Paridade exata de rotas/métodos/status/ordem nas jornadas isoladas de simulação,
  contratação, Pix com saldo/crédito e bloqueio após Sicoob. Mutações de sequência
  e ausência de contrato são detectadas. Sete produtos usam a mesma cotação do Motor.

## Fechamento efetivo

| Execução | Resultado |
| --- | --- |
| Integral `artifacts/chg13-full.xml` | 154 aprovados, uma expectativa antiga de menu falhou,514,32s. |
| Rechecagem `artifacts/chg13-final-recheck.xml` | 53 aprovados,0 falhas/erros/pulos,157,54s. |
| Fechamento `artifacts/chg13-closeout.xml` | 12 BDD aprovados,0 falhas/erros/pulos,28,19s. |
| Consolidado por último resultado de cada caso | **155 testes distintos aprovados**,0 falhas/erros/pulos. |

A falha integral esperava cinco itens em Ferramentas; a expectativa foi atualizada
para os seis aprovados no CHG-13, mantendo a vedação de ocultar/fechar o Fluxo.
O consolidado não representa uma segunda execução integral. Rechecagem inclui
arquitetura/contratos, menu em múltiplos viewports, isolamento do Fluxo, fontes e
dimensões CHG-10, os20 BDD CHG-12 e os12 novos. Último fechamento também valida
controles desabilitados durante carregamento e a recusa Pix com sua consulta interna.
Um aviso de depreciação do validador OpenAPI existente apareceu na integral.

[Resultados por caso](chg13-results.json). Relatório JUnit consolidado:
`artifacts/chg13-consolidated.xml`. Fontes finais em `artifacts/chg13-source-manifest.json`.
Compilação Python e sintaxe JS verificadas. Constituição e DDL preservados byte a byte.

As **64 páginas finais** foram novamente renderizadas por Poppler, inspecionadas
visualmente nas16 pranchas e medidas com PyMuPDF: sem cortes/sobreposição, texto≥11pt.
Pypdf verificou fonte incorporada, ausência de imagens e igualdade entre textos
da prévia e do PDF. SVG e PDF compartilham as mesmas primitivas e referências de arestas.
O sumário é global; Nxx/página nas setas identifica a página local de cada cenário.
Exemplo final: `output/pdf/fluxogramas-cenarios.pdf`.

Paridade TCP adicional reproduzível: `artifacts/chg13_extra_parity.py`, com fonte
recusada/indisponível e confirmação integral do Pix com crédito em bancos temporários.
O teste CA-06 persistente também compara a confirmação de crédito e a recusa Pix.
CA-12 compara contratação e detecta mutações de rota/ordem/status; CA-04 usa as
sete modalidades e demonstra que alterar a política muda a margem didática.


## Limites

Ambiente LOCAL_WINDOWS, uma aplicação/porta por execução, SQLite temporário nos
testes e dados exclusivamente fictícios. Proxy com prefixo é um teste equivalente
de roteamento/recursos, não execução real no Google Colab/Drive/túnel.
Notebook mantém quatro células principais e usa requirements.txt; repositório
remoto não foi atualizado. Evidências de conversa com as áreas continuam pendentes.
Não altera DDL, Constituição, política financeira ou dimensões/fontes do simulador.

ReportLab4.4.10; pypdf6.6.0; PyMuPDF1.26.7; Poppler do runtime local;
Nunito peso450 incorporada, SIL OFL. FontTools4.61.1 usado apenas para preparar
a instância estática da fonte, sem dependência adicional no app.
