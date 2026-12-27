# CHG-16 — JSON vazio em uma linha e histórico em popup

Data: 26/12/2026 · Estado: **aprovado, implementado e validado localmente**.

Solicitação: “quando request ou responde, nao tiverem resposta, mostre apenas a altura de 1 linhas” e “historico da sessão seja um link clicavel, quando clico abre um popup, ao inves de descolapsar”. Proposta apresentada antes do código e aprovada explicitamente pelo usuário com **“aprovo”**, em 26/12/2026, conforme AGENTS.md §1.4.

## 1. Objetivo e requisitos

| ID | Requisito | Aceite |
| --- | --- | --- |
| RF-56 | Request e Response sem conteúdo útil ocupam uma única linha na área escura de JSON, com padding mínimo e o cabeçalho existente preservado. Estados com conteúdo voltam às alturas atuais. | CA-56 |
| RF-57 | Substituir o histórico expansível por um acionador com aparência de link e contador. Abrir um popup com a lista de chamadas; selecionar uma chamada fecha o popup e apresenta seu Request/Response no Raio-X sem repetir a operação. | CA-57 |

**O que é vazio:** ausência de corpo (`null`/`undefined`), objeto sem propriedades (`{}`), lista vazia (`[]`) ou texto vazio/somente espaços. Preservar o marcador real quando houver (`{}`, `[]`, `null` ou string JSON); usar “Sem conteúdo” para ausência sem representação JSON. Não acrescentar linhas ou alturas mínimas grandes nesses estados. “Uma linha” se refere ao corpo JSON, além do cabeçalho e do padding mínimo; não reduzir fontes.

**O que continua completo:** JSON com propriedades, inclusive um envelope que tenha `dados: {}` ou `dados: null`, é conteúdo e mantém a visualização normal. Não ocultar `meta`, auditoria, erros, motor ou arquitetura de dados. Valores `false` e `0` também são conteúdo válido.

**Histórico:** popup dedicado e amplo, com rolagem dentro da lista, título, botão Fechar, estado vazio e os mesmos itens/status/origem/ordem mais recente primeiro, respeitando o limite existente de 200 chamadas. O acionador será um botão visualmente apresentado como link, com indicação de diálogo, operação por teclado e sem navegar para outra URL. A lista usa um snapshot capturado na abertura para manter a seleção estável se novas chamadas chegarem; as chamadas posteriores estarão disponíveis na próxima abertura e continuam atualizando o contador principal. Não acrescentar busca, filtros, exportação ou novos endpoints.

## 2. Critérios BDD

1. **Dado** a página inicial sem chamada selecionada, **quando** o Raio-X aparecer, **então** os corpos de Request e Response ocupam uma linha, com fontes/cabeçalhos legíveis e sem expansão flexível do Response vazio.
2. **Dado** um Request ou Response ausente, `{}`, `[]` ou texto vazio, **quando** a chamada ou o histórico forem exibidos, **então** apenas aquele corpo fica compacto, sem exceção JavaScript e sem descartar a representação original disponível. CA-56.
3. **Dado** um corpo não vazio, inclusive `false`, `0` ou envelope com `dados` vazio, **quando** for exibido, **então** mantém seu conteúdo completo e a altura normal; alternar vazio/preenchido recalcula o estado dos dois cards independentemente. CA-56.
4. **Dado** o link do histórico, **quando** for acionado por clique, Enter ou Espaço, **então** abre um diálogo com estado vazio ou a lista capturada, sem expandir conteúdo na página, fazer HTTP ou alterar o Fluxo. CA-57.
5. **Dado** o popup aberto, **quando** for fechado pelo botão ou Escape, **então** o foco retorna ao acionador e a chamada selecionada, o Fluxo e o smartphone permanecem iguais. O foco fica restrito ao diálogo enquanto aberto. CA-57.
6. **Dado** uma chamada anterior no popup, **quando** for selecionada, **então** o popup fecha e o Raio-X exibe exatamente aquele snapshot, ajusta os cards vazios e permite ampliar seu JSON/documentação, sem replay HTTP nem mudança de Fluxo/auditoria. CA-56/57.
7. **Dado** novas chamadas enquanto o popup estiver aberto, **quando** selecionar um item já exibido, **então** seleciona o mesmo snapshot; ao reabrir, vê as chamadas novas na ordem correta. Reset não mantém popup/snapshot obsoleto aberto. CA-57.
8. **Dado** desktop, móvel ou prefixo de proxy Colab, **quando** abrir/rolar/fechar o popup e ampliar JSON, **então** cabe no viewport, tem rolagem interna e mantém os recursos inline/no-store, tipografia e acesso aos controles. CA-56/57.

## 3. Plano técnico e impactos

- Template: marcar cards inicialmente vazios; trocar `details.history/summary` pelo acionador e contador; mover a lista para um `<dialog>` dedicado com título e estado vazio.
- JavaScript: centralizar a identificação/renderização de corpo vazio para apresentação; não alterar o payload capturado. Tornar a leitura dos metadados tolerante a corpo ausente/primitivo. Atualizar compactação em chamadas ao vivo e seleção do histórico. Preservar JSON ampliado, documentação e tratamento de falhas.
- Históricos: `remember` continua registrando as chamadas/contador; a abertura captura uma lista independente para seleção estável. Abrir/fechar/selecionar não dispara HTTP. Fechar popup antes de outra inspeção/reset e restaurar foco com segurança.
- CSS: estado vazio com altura de uma linha e padding mínimo, sem `min-height:240px`/`flex:1` no Response vazio. Os cards preenchidos mantêm a regra atual. Estilos de link/diálogo/lista substituem apenas o histórico expansível; sem encolher fontes ou smartphone/painéis.
- Testes: atualizar seletores e expectativas de histórico expansível nos testes existentes; acrescentar verificações de alternância vazio/preenchido, seleção concorrente estável, teclado/foco, ausência de replay e proxy. Acrescentar manifesto incremental de assets, preservando os hashes históricos.

**Contratos/banco:** nenhum endpoint, schema, status HTTP, envelope, regra financeira, auditoria, retenção ou DDL muda. O popup usa o histórico local já existente. Nenhuma dependência ou célula adicional no notebook. Constituição preservada; CHG-14/15 continuam vigentes. RF-57 substitui exclusivamente a exigência anterior de histórico recolhível/expansível, inclusive no RF-22.

## 4. Tarefas e dependências

- [x] T-138 — Inspecionar implementação, definir estados/BDD e sincronizar documentos-base antes do código.
- [x] T-139 — Receber aprovação explícita deste CHG-16: “aprovo”, em 26/12/2026, antes do código.
- [x] T-140 — Implementar renderização compacta independente para JSON vazio e tolerância de apresentação a corpo ausente. RF-56.
- [x] T-141 — Implementar acionador/popup/snapshot/seleção/foco e integração com inspeções/reset. RF-57.
- [x] T-142 — Atualizar referências e validar os oito BDD, regressões afetadas, inline, teclado, geometria e concorrência de seleção. CA-56/57.
- [x] T-143 — Inspecionar capturas e registrar evidências/limites, preservando Constituição e entrega local.

Dependências: T-138 → T-139 → T-140/T-141 → T-142 → T-143. Não marcar critérios como aprovados antes da execução. Sem commit/push nesta proposta.

## 5. Validação concluída

Oito BDD aprovados;11 testes no fechamento com a versão final;56 testes distintos aprovados no consolidado das execuções direcionadas e rechecagens. Corrigidos eventos atrasados de fechamento/foco no inspetor e no histórico. Capturas desktop/móvel inspecionadas. [Evidências, execuções e limites](../../validation/chg16.md); resultados por caso em `validation/chg16-results.json`. Constituição preservada; entrega local.
