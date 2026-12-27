# CHG-24 — Marca Banestes e relações reais no Fluxo

26/12/2026. Aprovado explicitamente por “aprovo” antes do código; T-211…T-220 concluídas localmente. RF-69/70; RNF-29; CA-69/70.

## Resultado e reprodução

**124 testes distintos aprovados em uma execução da regressão afetada**, zero falhas/erros/ignorados, em 362.588s. Inclui os dez BDD novos. [Resultados por ID e módulos](chg24-results.json); log local `artifacts/chg24-suite.log`. Não é uma nova execução de toda a descoberta histórica e a contagem não soma rechecagens anteriores.

Reproduzir com `.venv\Scripts\python.exe -X utf8 -m unittest tests.test_chg24 tests.test_chg06 tests.test_chg10 tests.test_chg12 tests.test_chg18 tests.test_chg19 tests.test_chg21 tests.test_chg23_browser tests.test_chg22_23 tests.test_domain tests.test_browser -v`. Servidores Uvicorn/TCP reais, Chromium e SQLite temporário. Nenhum teste financeiro usa a sessão do usuário.

Nas primeiras verificações, a captura de detalhe tentou abrir uma segunda página no contexto de conveniência do Playwright e foi ajustada para uma página/contexto próprio; a comparação de geometria passou a usar a posição visual absoluta, pois offsetParent mudou ao tornar o painel relativo. Foram ajustes no harness. A validação final inclui os dez testes já corrigidos, não considera as execuções intermediárias como aprovadas.

## Implementação

- `app/static/img/logo-app-dobra-verde.svg`: composição vetorial do PNG original, com triângulo verde #4bad00 (75,173,0), obtido da referência limpa aprovada. `web/rendering.py` incorpora o original no SVG e o SVG em data URI. Cabeçalho/login conservam dimensões, letras e texto alternativo; PNGs originais, desktop e Sicoob intactos.
- Comparação Chromium/canvas em2172×724 comprovou que todos os pixels fora da região da dobra são iguais aos do original. A região verde tem mais de5000 pixels na cor de referência. Nenhuma imagem raster foi editada ou gerada; a mudança localizada é código SVG.
- `projectHTTPFlow` filtra contexto/identidades, deduplica por call_id e valida a relação pai/chamador; rejeita autorreferência/ciclos, conserva órfãos e ordem de apresentação. Chegada do pai reconcilia o filho existente, sem recriar seu card.
- Conectores SVG direcionais por par pai/filho representado; sem linha por adjacência. A→B/A→C compartilham a origem A; B→C não é inventado. Raízes independentes ficam desconectadas. Trilhos laterais de ancestrais passam ao lado dos demais cards; arrowhead marca o chamado e ponto marca o chamador. O badge HTTP mantém o estado, sem confundir uma linha verde com aprovação financeira.
- O marcador circular duplicado à esquerda foi substituído pelas âncoras/setas causais; o mesmo status permanece no badge do card. Tipografia, largura/alinhamento dos cards e espaço lateral existentes preservados. Cores de HTTP200/422 e decisão NEGADO permanecem independentes da ligação.
- SVG usa coordenadas do conteúdo rolável, ResizeObserver e atualização na revelação/reconciliação. Apenas atributos alterados são gravados; polling sem mudança não causa mutação nos conectores. A animação de entrada mantém160ms de opacidade, sem deslocar o card contra sua âncora; revelação entre cards permanece120ms. Reduced-motion, cancelamento por geração, foco e DOM estável preservados.
- Nome acessível informa método/endpoint pai, raiz do App ou chamador indisponível, sem acrescentar App aos títulos visíveis. SVG decorativo aria-hidden/focusable=false/pointer-events:none não captura interação ou leitura duplicada.

## Rastreabilidade

| BDD | Teste em tests/test_chg24.py | Evidência |
| --- | --- | --- |
| CA69-01 | test_ca69_01_fold_only_original_pixels_preserved | Cor, comparação independente de pixels, tamanho natural, marca compartilhada e alt. |
| CA69-02 | test_ca69_02_logo_inline_proxy_and_sizes | Proxy prefixado, no-store, três tamanhos e ausência de requisições de assets. |
| CA70-01 | test_ca70_01_independent_roots_have_no_connector | Dois GETs reais iniciados pelo App na mesma interação, nenhuma linha/aresta. |
| CA70-02 | test_ca70_02_nested_real_loan_chain | Empréstimo real com mais de três níveis, arestas iguais aos pais HTTP e âncoras conferidas na tela. |
| CA70-03 | test_ca70_03_siblings_and_another_root | Entrada real com dois filhos e outra raiz; duas arestas corretas e nenhuma entre irmãos/raiz nova. |
| CA70-04 | test_ca70_04_repeated_routes_error_and_decision | IDs distintos/mesma rota,422, sem resposta e200/NEGADO, sem alterar causalidade/status. |
| CA70-05 | test_ca70_05_orphan_late_parent_and_malformed_cycles | Subconjuntos/variações de eventos TCP para órfão, pai posterior, ciclos, autorreferência, UUID inválido e outra sessão. |
| CA70-06 | test_ca70_06_reveal_cadence_and_clear_generation | Relógio controlado120ms, somente pares revelados, geração anterior descartada e reduced-motion. |
| CA70-07 | test_ca70_07_geometry_fonts_resize_scroll_and_focus | Viewports, texto longo, geometria/rolagem, fontes e largura/posição contra CSS anterior independente; foco/inspeção estáveis. |
| CA70-08 | test_ca70_08_tools_history_and_json_do_not_change_edges | Ferramentas/histórico/JSON sem replay/alteração de arestas; render sem mudança não muta SVG. |

Fixtures de apresentação somente nos testes, derivadas de eventos HTTP reais, exercitam estados malformados/erros sem criar endpoints financeiros falsos na aplicação. Regressão também cobre Pix/cartão/parcelas/recuperação, crédito/Sicoob, limites/risco, capacidade/Medallion, migração e ownership, auditoria/idempotência, OpenAPI completo e legado, proxy, renderização, responsividade e isolamento das ferramentas.

## Revisão visual e integridade

Inspecionadas capturas `artifacts/browser/chg24-logo-1920.png`, `chg24-fold-detail.png`, `chg24-siblings-1920.png`, `chg24-tree-1366.png`, `chg24-tree-390.png` e `test_ca70_02_nested_real_loan_chain.png`. Dobra verde localizada, fontes/colunas preservadas, raízes separadas e ramificações apontando aos destinos. Na rolagem, uma linha pode continuar acima da área visível quando o pai está fora do viewport; sua origem continua sendo o card real no conteúdo, não o primeiro card visível.

Viewports novos:1920×1080,1366×768,1024×768,768×1024,390×844; regressões anteriores acrescentam outros limites de largura/altura e zoom. Comparação de geometria usa a projeção da curva SVG na tela, antes/depois de scroll/resize, e não só data attributes. Fontes comparadas ao CSS pré-CHG24 versionado em `tests/fixtures/style-pre-chg24.css`, sem depender do diretório ignorado artifacts.

[Integridade](chg24-integrity.json): baseline independente de230 arquivos; 28 fixtures históricas intactas. Na aplicação, mudaram somente app.js, style.css e web/rendering.py; foi acrescentado o SVG localizado. Dois consumidores de manifesto de testes incorporam o novo delta aprovado; os hashes anteriores não foram regravados. PNGs/fontes/DDL/notebook/dependências/Constituição preservados. Sem migração, reset ou alteração de backend de negócio. OpenAPI3.0.3/60 caminhos e envelopes revalidados. `node --check` passou; AGENTS.md/material-apoio/runtime continuam ignorados pelo Git.

## Entrega e limites

Entrega local em `http://127.0.0.1:8000`; recarregar com Ctrl+F5. Entrar no App mostra Entrada chamando seus dois serviços; consultas independentes da mesma tela não são ligadas. Pix, empréstimos e Sicoob usam a mesma projeção por eventos reais. O catálogo/PDF didático permanece separado e não foi redesenhado neste CHG.

Sem commit/push/publicação, execução real no Colab/Drive ou teste de monitores físicos nesta rodada. Proxy/inline/notebook foram verificados localmente. Sem dado pessoal real ou captura privada adicionada. A validação é do protótipo e continua sujeita à governança de evidências das áreas já documentada.
