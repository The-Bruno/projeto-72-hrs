# CHG-28 — Evidências obrigatórias e atualização no Google Colab

## Correção de CA80-01 — dependências do Colab (27/12/2026)

Falha relatada na célula 1: `pip check` global retorna 1 e interrompe a inicialização. O pacote conflitante ainda não foi identificado na saída enviada. Correção dentro da atualização Colab já aprovada, sem nova função de negócio: exibir integralmente o diagnóstico global e validar obrigatoriamente os requisitos fixados do simulador e sua árvore de dependências ativas, considerando marcadores e extras. Conflitos de pacotes que não participam dessa árvore são avisos visíveis; pacote ausente, versão incompatível ou violação de constraint na árvore impede continuar. Falha de execução do diagnóstico também impede continuar. Instalação bem-sucedida não constitui prova de compatibilidade.

**BDD complementar:** Dado um ambiente com conflito somente em pacote externo à árvore, quando iniciar a célula 1, então exibir o diagnóstico e continuar após validar a aplicação. Dado um conflito direto/transitivo, dependência ausente ou constraint incompatível da aplicação, quando validar, então interromper identificando o requisito. Dados marcadores e extras, quando percorrer a árvore, então considerar apenas os requisitos ativos. Gerador/notebook sincronizados; sem mudança REST, SQLite, auditoria ou Constituição. Testes devem reproduzir esses casos sem depender de um Colab real.

O XML integral de 27/12 registra 276 testes aprovados; o reflog registra envio de `02d7437` por push. Isso não valida a inicialização no Colab, cuja falha motivou esta correção. Resultados anteriores de bloqueio abaixo descrevem a rodada anterior.

**Aprovado explicitamente por “Aprovado.” em 26/12/2026, antes do código, incluindo o ajuste pontual de C-05. Publicação autorizada.** Implementação local validada; publicação bloqueada pelo ambiente.

## 1. Objetivo e diagnóstico

Atender a “Quero só o que for obrigatório” e “E quero publicar, atualizar, no Google Colab”. Substituir a auditoria automática de quase toda operação de domínio por uma política explícita de evidências dos procedimentos regulatórios demonstrados. Publicar o conjunto aprovado de evoluções locais no repositório existente e atualizar o notebook.

Hoje `Context.finish` grava request/resultado para operações não técnicas e erros de domínio; consultas de preferências, parcelas, destinatário Pix e da própria auditoria acabam recebendo cinco anos por padrão. `technical=True` também interfere na coordenação da execução. Não basta usá-lo para desligar auditoria: validação, exclusão, recibos, idempotência e atomicidade financeira devem continuar funcionando.

O fluxo em tempo real continuará mostrando somente chamadas HTTP reais e conectores causais, conforme CHGs anteriores. Guardar uma evidência não cria um endpoint nem um card ilustrativo.

## 2. Fundamentos e limites

Fontes primárias consultadas em 26/12/2026:

- [Resolução BCB 601/2026, art. 8º](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=601&tipo=Resolu%C3%A7%C3%A3o+BCB): guarda mínima de cinco anos dos procedimentos abrangidos, incluindo painel, simulações, avaliações e documentação das medidas efetivamente adotadas diante de endividamento desproporcional. A norma não determina um log completo de cada HTTP ou clique. As regras principais têm vigência diferida para julho de 2027; o protótipo demonstra sua aplicação antecipadamente.
- [Resolução BCB 602/2026, art. 9º e Capítulo III](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=602&tipo=Resolu%C3%A7%C3%A3o+BCB): guarda mínima de cinco anos dos procedimentos do capítulo; abrange escolhas/revogações, tratamento de clientes que demandam atenção qualificada e avaliações de adequação das ofertas. Não se restringe ao botão de ativar/desativar. Vigência principal em março de 2027.
- [Resolução BCB 603/2026](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=603&tipo=Resolu%C3%A7%C3%A3o+BCB): disciplina a oferta de crédito durante o Pix. Não atribuir automaticamente cinco anos a toda consulta ou pagamento Pix com base apenas no número desta resolução. Evidências de autorização e análise devem indicar o procedimento e o fundamento de guarda efetivamente aplicável, inclusive 601/602 quando pertinente.
- [Resolução CMN 5.037/2022, art. 12, §3º](https://www.bcb.gov.br/estabilidadefinanceira/exibenormativo?numero=5037&tipo=RESOLU%C3%87%C3%83O+CMN): autorização de consulta ao SCR conservada por cinco anos desde a última consulta, independentemente de contratação. A data de assinatura isolada não determina esse vencimento.

Esta matriz delimita a evidência regulatória das jornadas simuladas; não é uma tabela universal de todos os documentos e prazos de um banco em produção. Registros financeiros, contratos, parcelas, idempotência e dados operacionais continuam existindo nos respectivos módulos, sem receber automaticamente a política de auditoria de cinco anos. A mudança não reinterpreta os limiares de risco, a carência demonstrativa ou as regras de autorização já aprovadas. Evidências das áreas permanecem pendentes; não alegar homologação jurídica.

## 3. RF-78 / CA-78 — Política explícita por procedimento

Criar catálogo de política em código com evento, condição de aplicabilidade, fundamento, conteúdo mínimo e marco de contagem. O padrão é não produzir uma nova evidência regulatória. A decisão considera o procedimento efetivamente executado e o resultado, não apenas método HTTP, nome de rota ou status.

| Procedimento | Evidência a preservar | O que não gera cópia regulatória isolada |
| --- | --- | --- |
| Salvar/alterar/revogar preferências de ofertas | Conta/sessão fictícias, versão anterior/nova, escolhas e autorização Pix quando aplicável, UTC e fundamento do procedimento | GET de preferências, abrir formulário, fechar aviso, versão conflitante que não altera escolhas |
| Avaliar/disparar oferta ativa | Escolha vigente, modalidade, avaliação de capacidade/adequação, versão das regras, decisão, bloqueio e medida efetivamente tomada | Consulta/leitura comum de notificação; não inventar lembrete obrigatório que o sistema não executou |
| Painel e avaliação prospectiva de crédito | Snapshot necessário de métricas/fontes/linhagem, simulação, decisão, alerta e medida realmente emitidos; vínculo com contratação e ciência já existente | Poll de transporte, catálogos, releitura do mesmo recibo; não duplicar um procedimento por cada salto HTTP |
| Consentimento e utilização de fontes | Decisão/versionamento e comprovação necessária ao procedimento; autorização SCR vinculada à última consulta realizada | Consulta comum do estado do consentimento; não afirmar que OF e SCR têm uma única autorização legal em produção |
| Crédito pessoal, cartão Pix e Sicoob | Avaliação efetivamente realizada, resultado e vínculo financeiro necessário ao procedimento abrangido | Reserva técnica, cancelamento técnico de reserva ou reconciliação sem nova decisão não criam prova regulatória duplicada |
| Pix com saldo | Dados operacionais/financeiros continuam no módulo Pix | Buscar/confirmar destinatário, ler formas de pagamento e pagar com saldo não recebem cinco anos automaticamente por estas três resoluções |
| Entrada, saúde, contas, documentação, regras, parcelas, contratos, auditoria, reset e ferramentas | Registros operacionais necessários a cada função, quando existentes | Nenhuma nova evidência de cinco anos pelo mero acesso, leitura, navegação ou reset |

Negativa regulatória efetivamente avaliada continua documentada. JSON inválido, conta inexistente, chamada interna inválida, conflito de idempotência ou falha técnica antes da avaliação não são automaticamente uma negativa regulatória. Se uma avaliação ocorreu antes de uma falha posterior, preservar a avaliação e seu desfecho real sem indicar contratação inexistente.

Deduplicar por identidade do procedimento/recibo e versão do conteúdo relevante, não por status nem somente por correlação: uma interação pode conter decisões diferentes. Reutilizar prova da mesma execução sem multiplicá-la em cada camada; nova escolha ou nova avaliação relevante continua gerando evidência própria. Uma consulta SCR realmente nova registra seu marco mesmo quando a avaliação do consumidor reutiliza o mesmo snapshot.

## 4. RF-79 / CA-79 — Transparência e preservação

O envelope mantém `auditoria`. Sem procedimento aplicável: `registrada=false`, `aplicavel=false`, identificadores/datas/política/hash nulos e referências vazias. Sem badge de cinco anos. Quando o retorno apenas referencia prova preexistente, distinguir referência de criação nesta chamada e mostrar seus fundamentos. Não rotular toda operação de negócio sem evidência como “chamada técnica”.

Adicionar campos compatíveis de fundamento e marco: `fundamentos` (lista de norma/artigo/procedimento), `marco_retencao` e `retencao_efetiva_ate`, opcionais/nulos para legado. `retencao_ate` e hash de uma prova antiga permanecem íntegros; quando houver extensão por consulta SCR, a data efetiva deriva de marcos append-only e fica explicitamente identificada. A consulta de auditoria informa os vínculos e a política vigente sem gravar uma evidência de sua própria leitura. OpenAPI 3.0.3 documenta os estados e a distinção entre data original e efetiva.

Minimizar o payload persistido por tipo de procedimento. Preservar dados suficientes para reproduzir a decisão, valores simulados, ciência/alertas existentes e referência das fontes/regras, sem copiar indiscriminadamente todo trace/envelope ou dados irrelevantes do destinatário. A contratação que hoje recupera o request da auditoria deve continuar tendo seu contexto íntegro no proprietário correto; não remover essa dependência sem preservar o funcionamento e a rastreabilidade.

Histórico já gravado não será apagado ou reescrito. Reset, migração e atualização no Colab preservam as provas e hashes existentes; não implementar expurgo automático neste CHG. Cinco anos é mínimo nas normas citadas, não promessa de eliminação incondicional ao vencer uma data. UUID, correlação, UTC e SHA-256 são mecanismos técnicos do projeto, não formatos impostos literalmente pelas normas.

## 5. Alteração pontual proposta à Constituição C-05

**A substituição de C-05 foi aprovada explicitamente e aplicada, preservando os demais princípios.** Texto aprovado:

> ## C-05 — Evidências regulatórias e retenção fundamentada
>
> Somente procedimentos com fundamento regulatório identificado produzem evidências de guarda obrigatória. Cada tipo de evidência deve identificar sua finalidade, conteúdo necessário, fundamento, prazo mínimo e marco de contagem; o prazo de cinco anos não se aplica automaticamente a chamadas HTTP, acessos ou navegação. As evidências preservam UUID, correlação, UTC, integridade SHA-256 e histórico append-only. Marcos posteriores exigidos pela norma, como a última consulta ao SCR, devem ser vinculados sem reescrever a prova original. Reiniciar ou atualizar a demonstração não apaga nem reescreve evidências. Retenção lógica no SQLite deve ser apresentada com seus limites de armazenamento e persistência, sem promessa de inviolabilidade física do Colab. Nenhuma eliminação automática decorre apenas do vencimento de uma data de referência.

Não alterar outros princípios nem adicionar regras operacionais do agente à Constituição.

## 6. Plano técnico, contratos e dados

1. Preservar baseline de arquivos, OpenAPI e bancos sintéticos existentes; mapear todos os pontos de auditoria e os consumidores que dependem da prova. Separar classificação de auditoria da classificação técnica/transacional no executor HTTP.
2. Aplicar política explícita no domínio/coordenação e no salvamento atômico: evidências financeiras obrigatórias acompanham a transação e o recibo; ausência de obrigação não desativa validação, bloqueio de concorrência, autorização ou idempotência. Falha ao gravar prova obrigatória não pode produzir contratação sem prova. Chamadas internas mantêm HTTP real, donos e permissões atuais.
3. Criar migração administrativa seguinte, com backup/rollback e sem alterar checksums anteriores. Proprietário Auditoria mantém vínculos append-only de marcos de retenção; demais módulos comunicam marcos por contratos, sem acesso cruzado a tabelas. A autorização utilizada em consulta SCR é identificada explicitamente; o marco é registrado somente após consulta efetiva, vinculado à versão utilizada. Revogação não elimina prova de consulta anterior.
4. DDL proposto para o novo vínculo, além de índice por evidência/fundamento/marco e triggers imutáveis:

```sql
CREATE TABLE audit_marcos_retencao (
  marco_id TEXT PRIMARY KEY,
  evidencia_id TEXT NOT NULL REFERENCES audit_evidencias(evidencia_id),
  fundamento TEXT NOT NULL,
  tipo_marco TEXT NOT NULL,
  procedimento_id TEXT NOT NULL,
  marco_utc TEXT NOT NULL,
  retencao_minima_ate TEXT NOT NULL,
  timestamp_utc TEXT NOT NULL,
  hash_sha256 TEXT NOT NULL,
  UNIQUE(evidencia_id, fundamento, tipo_marco, procedimento_id)
);
CREATE INDEX ix_audit_marcos_evidencia ON audit_marcos_retencao(evidencia_id, fundamento, marco_utc);
CREATE TRIGGER audit_marcos_no_update BEFORE UPDATE ON audit_marcos_retencao
BEGIN SELECT RAISE(ABORT, 'marcos de retencao sao imutaveis'); END;
CREATE TRIGGER audit_marcos_no_delete BEFORE DELETE ON audit_marcos_retencao
BEGIN SELECT RAISE(ABORT, 'marcos de retencao sao imutaveis'); END;
```

O tipo real da FK deverá coincidir com a coluna existente. Projeção de prazo efetivo usa o maior prazo aplicável à prova, sem sobrescrever o documento canônico. Nova consulta SCR acrescenta marco com idempotência por consulta; retry do mesmo recibo não estende artificialmente a data. O nome/tipo do procedimento e o fundamento não aceitam texto arbitrário vindo do cliente.

5. Atualizar schemas compartilhados, documentação da operação, auditoria do Raio-X, ferramenta de auditoria e catálogo de cenários/PDF afetados. Não criar cards de auditoria no Fluxo. Atualizar testes legados cujas expectativas eram guarda generalizada e fixtures incrementais, mantendo fixtures históricas como evidência do contrato anterior.

## 7. RF-80 / CA-80 — Publicação e Colab

Publicação autorizada pelo pedido mais recente, substituindo a restrição de entrega local das rodadas anteriores para esta entrega. Usar `origin=https://github.com/jorgyan-lab/desafio-72-hrs-v2.git`, branch `main`, sem reinitializar Git nem forçar push. Há evoluções aprovadas CHG-05…27 ainda locais; revisar o conjunto completo necessário para entregar a versão atual, sem inventar commits históricos que não ocorreram. Separar primeiro documentação SDD e depois implementação em commits Angular Conventional Commits por responsabilidade/coerência do estado final, revisando o staged de cada um.

Conferir `.gitignore` e arquivos candidatos antes do commit: excluir AGENTS.md, material-apoio/, bancos, ambientes, artefatos de runtime, credenciais e conteúdo pessoal. `output/` não será incluído automaticamente; revisar pertinência e conteúdo. Publicar apenas recursos limpos autorizados. Não trocar ou sobrescrever mudanças desconhecidas do remoto: verificar divergência antes de integrar.

Sincronizar `tools/build_notebook.py` e `colab/simulador_banestes.ipynb`; notebook sem outputs privados. Manter quatro células principais, `main`/repositório corretos, impressão do commit carregado, recursos inline/no-store/fetch relativo e loopback na porta8000. Ao reexecutar uma atualização, encerrar servidor anterior e carregar módulos novos com segurança ou instruir reinício do runtime antes de Executar tudo; não deixar thread antiga servir código anterior após `git pull`. Banco local/Drive existente é migrado com preservação de dados, não resetado para atualizar código.

Validar geração/compilação das células, instalação com dependências fixadas, migrações em SQLite novo/existente, HTTP entre módulos e proxy local com prefixo. Executar suíte completa e BDD novos antes do push. Registrar separadamente execução real no Colab, se disponível, de validação local das mesmas células; não declarar Colab real/Drive validados sem fazê-lo. Confirmar SHA remoto após o push e fornecer link do notebook e instruções de atualização do runtime.

Link previsto: [Abrir no Colab](https://colab.research.google.com/github/jorgyan-lab/desafio-72-hrs-v2/blob/main/colab/simulador_banestes.ipynb).

Na inspeção documental desta rodada, `git ls-remote` falhou ao conectar a github.com:443 e o perfil declara `.git` somente leitura. Esses são limites do ambiente a conferir na execução, não ausência de autorização de publicação. Não contornar as proteções nem registrar push realizado sem confirmação remota.

## 8. RNF-33 — Integridade, compatibilidade e verificação

Preservar fundos, fontes, navegação, preferências/Pix/risco, donos de tabelas, Medallion, orçamento/transporte interno, causalidade, segurança de execução e idempotência. Retenção por anos-calendário UTC, incluindo 29/02 e múltiplos fundamentos. Dados exclusivamente sintéticos. Atualização compatível com banco persistido e recibos legados; nenhum histórico é convertido silenciosamente em uma prova nova. Mudanças REST são aditivas nos metadados, sem mudar os status financeiros aprovados.

## 9. BDD — Dado / Quando / Então

1. **CA78-01 — Acessos comuns.** Dado um banco sintético, quando abrir/entrar no app, ler preferências/parcelas/contratos/catálogos/auditoria, navegar ou resetar, então nenhuma nova evidência regulatória é criada por essas ações e o envelope não indica cinco anos.
2. **CA78-02 — Escolha efetiva.** Dadas preferências atuais, quando salvar autorização, recusa explícita ou revogação válida, então preservar versão/escolhas e fundamento em prova íntegra; GET, fechamento de popup e conflito de versão não criam provas equivalentes.
3. **CA78-03 — Oferta avaliada.** Dada oferta ativa permitida ou bloqueada após avaliação, quando concluir a decisão, então preservar avaliação, escolhas/regras utilizadas e desfecho real com fundamento602; um erro técnico anterior não é convertido em decisão regulatória.
4. **CA78-04 — Painel e crédito.** Dados painel, simulação aprovada e simulação bloqueada por risco/pro-forma, quando executar os procedimentos, então preservar os dados necessários da avaliação e medidas efetivamente tomadas, referenciando as fontes; saltos internos e releitura do recibo não multiplicam a mesma prova.
5. **CA78-05 — Fontes e SCR.** Dada autorização utilizada, quando consultar SCR efetivamente em datas diferentes, então o prazo efetivo da comprovação acompanha última consulta+cinco anos; retry do mesmo recibo não acrescenta marco, e revogar não apaga a prova. Consulta de estado sem uso de fonte não estende prazo.
6. **CA78-06 — Pix e cartão.** Dado Pix com saldo, quando consultar/confirmar destinatário, formas e pagar, então conservar transação/idempotência sem badge genérico de cinco anos; dadas operações com crédito/cartão, preservar avaliações e vínculos obrigatórios sem duplicação por reserva/reconciliação técnica.
7. **CA79-01 — Prova e exibição.** Dados retornos sem prova, com nova prova ou referência a prova anterior, quando visualizar Raio-X e auditoria, então distinguir aplicabilidade/criação/referência e mostrar fundamento/data efetiva corretos; Fluxo permanece restrito às APIs reais.
8. **CA79-02 — Erro e atomicidade.** Dadas falhas antes/depois da avaliação e falha no armazenamento obrigatório, quando tentar contratar, então não gerar negativa fictícia nem contratação sem prova exigida; autorização, locks, rollback e replay conservam suas garantias.
9. **CA79-03 — Legado e minimização.** Dado banco com evidências/contratos/cartão anteriores, quando migrar, reiniciar ou resetar, então preservar contagens/hashes/recibos/FKs existentes; novas provas contêm somente campos previstos na política, e marcos recusam UPDATE/DELETE.
10. **CA79-04 — Datas e contrato.** Dados anos bissextos, nova consulta e múltiplos fundamentos, quando calcular prazos e validar OpenAPI3.0.3, então as datas e distinção original/efetiva são consistentes e contratos anteriores seguem consumíveis.
11. **CA80-01 — Atualização do notebook.** Dado notebook gerado do repositório correto e runtime novo ou anterior, quando atualizar e Executar tudo conforme instruções, então carregar o commit esperado e código novo, servir assets inline/HTTP interno, migrar o SQLite preservado e não reutilizar servidor antigo inadvertidamente.
12. **CA80-02 — Publicação verificável.** Dada suíte completa aprovada e arquivos revisados, quando commitar documentos separadamente do código e fazer push normal, então main remoto corresponde ao SHA entregue e o link Colab aponta para a versão publicada; qualquer impedimento é relatado sem alegar sucesso.

## 10. Tarefas e gate

- [x] **T-247** — Inspecionar política atual, fundamentos primários, Git/notebook e registrar CHG-28 nos documentos-base antes do código.
- [x] **T-248** — Obter aprovação explícita do CHG-28 e da substituição proposta de C-05.
- [x] **T-249** — Preservar baseline e inventariar dependências de provas, ações, testes e arquivos de publicação.
- [x] **T-250** — Implementar política explícita por procedimento, minimização e separação da coordenação transacional.
- [x] **T-251** — Migrar vínculos append-only, marcos SCR/prazos e metadados de contrato com compatibilidade histórica.
- [x] **T-252** — Atualizar apresentação da auditoria, documentação e cenários sem alterar o Fluxo HTTP.
- [x] **T-253** — Sincronizar notebook/gerador e atualização segura do servidor/SQLite persistido.
- [ ] **T-254** — Executar doze BDD, suíte completa, migrações, OpenAPI e verificação visual/proxy/notebook.
- [ ] **T-255** — Sincronizar evidências/SDD, revisar privacidade e criar commits documentais/implementação separados.
- [ ] **T-256** — Publicar main, verificar SHA remoto e entregar link Colab com limites de validação reais.

T-247 → aprovação T-248 → T-249 → T-250/251/252/253 → T-254 → T-255 → T-256. Revisão local de arquivos não equivale a commits ou push. A negativa de escrita Git e a falha de conexão são limites do ambiente, não falta de autorização do usuário.

## Resultado e limites da execução

**Implementado e validado localmente:** 276 testes distintos aprovados no consolidado, sem falhas ou pulos pendentes; inclui14 verificações novas de auditoria/Colab/UX e rechecagens dos consumidores afetados. [Evidências, execuções e limites](../../validation/chg28.md). Migração6, fontes, contratos e recibos preservados; C-05 modificada somente no trecho aprovado. **Publicação pendente:** index.lock com permissão negada; a leitura do remoto foi recuperada, mas main permanece no commit antigo. Nenhum commit/push novo. CA80-02 não tem aceite remoto; Colab/Drive reais não executados nesta rodada.

T-247…T-253 concluídas. T-254 conserva pendência de aceite remoto CA80-02; os testes técnicos estão aprovados. T-255 tem revisão/SDD/privacidade concluídos, mas commits bloqueados. T-256 bloqueada pela escrita Git neste perfil; leitura do remoto recuperada. O script tools/publish.ps1 foi atualizado para a estrutura atual, separação SDD/código, verificação de divergência e SHA remoto, sem publicação de output/ ou arquivos privados. Fonte do script validada pelo parser PowerShell; ele não foi executado até o push nesta sessão.

Consulta final: origin/main e HEAD local antigo coincidem em8205ee86bc1ff772a50f5d427b15218fb37a4296. Rede de leitura disponível; git add -- sdd novamente negado por index.lock. Não houve commit/push desta entrega.
