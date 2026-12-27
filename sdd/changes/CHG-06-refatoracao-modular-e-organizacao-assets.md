# CHG-06 — Refatoração modular do backend e organização da interface

Data: 24/12/2026 · Estado: **implementado e validado localmente; 90 testes aprovados; sem commit/push**.

Aprovação registrada antes da refatoração em 24/12/2026: após a proposta preparada, o usuário reiterou explicitamente “refatore”. T-69 concluída; entrega local sem commit/push.

## Objetivo

Atender aos pedidos de separar os arquivos misturados em `app/static/` e refatorar as responsabilidades concentradas em `app/main.py`. A aplicação continuará sendo um monólito modular FastAPI/SQLite, executável localmente e no Google Colab. A refatoração altera a organização interna e preserva os comportamentos aprovados, incluindo RF-35/CHG-05. O CHG-05 possui aprovação e validação próprias; a aprovação dele não autoriza esta refatoração.

## Requisitos

**RF-36 — Backend organizado por responsabilidade.** `app/main.py` terá a factory `create_app`, configuração/instanciação dos componentes e registro de routers, erros e OpenAPI. Rotas ficam em `APIRouter` por assunto; schemas Pydantic em pacote próprio; casos de uso e coordenação em serviços; SQL operacional em repositórios; transporte dos provedores simulados em integrações; renderização da página em módulo web. Algoritmos financeiros, motor explicável e capacidade Medallion continuam únicos, sem cópias de regras em routers ou adapters.

**RF-37 — Interface organizada por tipo de recurso.** HTML em `app/templates/`; CSS, JavaScript próprio, imagens, fontes e bibliotecas externas em subpastas explícitas. Atualizar renderizador, instalador de Chart.js, ferramentas, documentação e testes que usam os caminhos antigos. Preservar os bytes dos binários/imagens/fontes e licenças; apenas as cinco imagens limpas autorizadas permanecem no produto.

**RNF-15 — Refatoração com equivalência verificável.** Preservar métodos, URLs, status, campos/unidades, validações, nomes de schemas/operationIds, auditoria, transações, idempotência, correlação, fluxo e apresentação aprovados. Importar módulos não inicia servidor, cria banco ou dispara rede. Uma aplicação não compartilha Store, lock ou sessão mutável com outra factory. Sem nova dependência de execução, alteração de DDL ou remodelagem do banco neste incremento.

CA-36 cobre modularidade/compatibilidade; CA-37 cobre arquivos/renderização. Critérios detalhados abaixo.

## Estrutura proposta

Os nomes de arquivos por assunto poderão ser agrupados quando compartilharem uma responsabilidade real; não criar pastas vazias ou wrappers sem função. A separação e as dependências abaixo são obrigatórias.

```text
app/
  __init__.py
  main.py                       # create_app e composição
  api/
    dependencies.py             # acesso aos componentes da aplicação por Request/Depends
    execution.py                # ciclo HTTP, contexto, auditoria e idempotência
    exceptions.py               # handlers de erros
    openapi.py                  # geração/enriquecimento 3.0.3
    audit_policy.py             # classificação técnica por método/operação
    routers/
      demo.py                   # saúde, estado e reset
      contas.py                 # contas e entrada explícita
      consentimentos.py         # preferências e Open Finance
      capacidades.py            # painel e catálogo
      motor.py                  # leitura de regras
      credito.py                # simular, contratar, operações e parcelas
      ofertas.py                # disparos e notificações
      pix.py                    # destinatário, confirmação, formas e pagamento
      auditoria.py              # consulta de evidências
      observabilidade.py        # leitura de eventos
      externas.py               # OF, SCR e Sicoob simulados
      web.py                    # página e documentação
  schemas/                      # common, contas, consentimentos, credito, pix, demo
  services/                     # casos de uso por assunto, contexto/resultado e evidências
  repositories/                 # acesso operacional ao SQLite por assunto
  integrations/                 # adapters HTTP dos provedores locais simulados
  web/
    rendering.py                # montagem do HTML com recursos inline
  shared/                       # erros de domínio e cálculos/utilitários compartilhados
  engine/                       # motor/árvore já existentes
  capabilities/painel_dividas/   # pipeline corporativo já existente
  storage/                      # conexões, DDL, seeds, transações e backup
  templates/
    index.html
  static/
    css/style.css
    js/app.js
    img/                        # somente as cinco imagens autorizadas
    fonts/nunito/
      nunito.ttf
      NUNITO-OFL.txt
    vendor/
      VENDOR.md                 # versões, fontes e licenças
      chartjs/chart.umd.js
```

`app/core.py`, `app/models.py`, `app/api_documentation.py`, `app/audit.py`, `app/audit_policy.py`, `app/finance.py` e `app/domain.py` terão responsabilidades distribuídas nos pacotes correspondentes; atualizar seus consumidores internos e ferramentas. Não conservar uma segunda implementação antiga em paralelo. A interface Python pública preservada para execução é `app.main:create_app`; testes de domínio usarão os módulos responsáveis após a movimentação.

## Plano técnico e dependências

1. Concluir a validação local do CHG-05 como referência de comportamento. Inventariar operações, nomes de schemas/operationIds e hashes dos recursos antes de movimentá-los.
2. Extrair tipos compartilhados e schemas mantendo nomes/identidade dos modelos públicos. Infraestrutura de armazenamento mantém as conexões/transações existentes; repositórios recebem a conexão da unidade de trabalho, sem commits independentes que quebrem a atomicidade de contrato/auditoria/idempotência.
3. Extrair serviços por assunto e persistência operacional dos handlers. Serviços não dependem de FastAPI/Request/Response. O motor mantém regras, ordem e arredondamento; a capacidade mantém deduplicação, linhagem, cache e consumidores. Persistência dessas capacidades usa repositórios sem replicar algoritmos.
4. Isolar a integração HTTP ASGI local de Open Finance/SCR e a origem Sicoob. Propagar os mesmos headers/correlação/consentimento; nenhum adapter acessa banco real. Consultas externas GET continuam fora do lock de escrita da chamada raiz para evitar deadlock.
5. Extrair o executor HTTP, handlers de exceções e política de auditoria. Usar componentes por aplicação via `app.state`/dependências, sem importar a factory de dentro dos serviços. Preservar o tratamento técnico inclusive nos erros do CHG-05 e a proteção de evidência nas operações de negócio.
6. Registrar APIRouters por assunto. Rotas limitam-se a transporte/validação/dependências e delegação; não contêm SQL ou implementação de decisão financeira. Registrar caminhos literais antes de parâmetros quando necessário e conservar nomes estáveis usados por OpenAPI/x-demo.
7. Extrair montagem da página e mover assets. Resolver caminhos a partir de `__file__`/diretório da aplicação, sem depender do diretório de trabalho. O HTML continua montado com CSS/JS/Chart.js/imagens/fonte inline/base64, no-store e fetch relativo. Subpastas do repositório não viram dependência de downloads no navegador.
8. Atualizar `tools/fetch_vendor.py` para criar o destino `static/vendor/chartjs/` e obter apenas a versão fixa já adotada quando ausente; a aplicação não baixa recursos ao importar/servir a página. Preservar fallback de gráficos existente. Sincronizar gerador/notebook se houver caminhos impactados; manter repositório GitHub, quatro células principais, porta8000, variáveis de DB/backup e factory.
9. Atualizar imports de testes/ferramentas e caminhos da documentação vigente. Referências históricas dos relatórios continuam identificadas como históricas. Validar regressão antes de considerar a organização concluída.

## Impacto em contratos e banco

As 29 operações documentadas continuam agrupadas pelos routers acima. Sem mudança de `/api/v1/*`, `/external/*`, GET `/`, `/docs`, `/openapi.json`, contratos entre squads, versão1.0.0, OpenAPI3.0.3 ou envelope. Preservar filtros, headers, política técnica do CHG-05, retenção lógica e snapshots documentais.

Não alterar DDL, chaves, seeds, limiares, dados de contas, fórmulas, política de crédito ou classificação de operações além do CHG-05 já aprovado. Reabrir banco existente sem apagar/recriar evidências; hashes/timestamps/retencao_ate anteriores permanecem idênticos. Repositórios continuam usando SQLite nativo e SQL parametrizado.

O layout v2, os rótulos já corrigidos e os 120ms são referência de equivalência visual/funcional. Não há redesign associado à reorganização de arquivos. Constituição e materiais privados permanecem intactos. Entrega local; sem commit/push nesta rodada. Após solicitação futura de publicação, separar commits SDD, refatoração backend, arquivos da interface e testes no padrão Conventional Commits.

## Critérios BDD

**CHG06-CA-01 — Responsabilidades e inicialização.** Dada a nova estrutura; Quando inspecionar e importar os módulos; Então main apenas compõe a aplicação, routers delegam sem SQL/regra financeira, serviços independem de FastAPI e importação não cria arquivos DB, inicia servidor ou acessa rede. Duas factories com bancos temporários possuem estados/locks isolados, sem dependência circular.

**CHG06-CA-02 — API compatível.** Dado inventário anterior e schema OpenAPI válido; Quando comparar após a refatoração e executar as chamadas; Então manter conjunto método/rota, nomes dos schemas/operationIds e contratos/validações, status, unidades, headers e dados. Normalizar somente valores realmente variáveis de execução nas comparações. Operações externas continuam explicitamente simuladas e a rota literal do catálogo/parcelas continua acessível.

**CHG06-CA-03 — Transações, erro e auditoria.** Dadas operações aprovadas, negadas, repetidas, concorrentes e falha de persistência de evidência; Quando percorrer os novos módulos; Então preservar rollback, idempotência, proteção de margem, retorno de erros e correlação. Boot/contas/regras não geram evidência conforme CHG-05, inclusive em erros; ações de domínio continuam auditadas. Integração OF/SCR não trava no lock da raiz.

**CHG06-CA-04 — Dados existentes e Medallion.** Dado banco sintético existente com contratos, consentimentos e evidências; Quando reabri-lo e executar painel/decisão após refatoração; Então conservar DDL/registros anteriores, hashes, retenção e proteção append-only, deduplicar OF/SCR e publicar as mesmas métricas/cache/linhagem para App/Risco/CRM. Regras e pro-forma produzem os mesmos resultados para os três perfis.

**CHG06-CA-05 — Recursos organizados e íntegros.** Dados recursos inventariados; Quando conferir os novos diretórios e servir GET `/`; Então cada arquivo reside na pasta correspondente, imagens/fontes/biblioteca/licenças conservam conteúdo, placeholders são resolvidos, não há cópias antigas redundantes e somente imagens limpas autorizadas são usadas. CSS/JS/fonte/imagens/gráficos renderizam sem buscar assets adicionais no navegador.

**CHG06-CA-06 — Interface equivalente.** Dadas as jornadas e cinco resoluções aprovadas; Quando navegar, consultar docs/ampliar JSON, selecionar histórico, ocultar fluxo, trocar rapidamente de ação e contratar/recusar; Então manter composição v2, participantes reais, cadeia120ms/cancelamento/movimento reduzido, acessibilidade e respostas reais, sem regressão por mudança de caminhos.

**CHG06-CA-07 — Local e Colab.** Dado comando local existente ou notebook; Quando iniciar a mesma factory e acessar a página sob prefixo de proxy; Então funcionar com SQLite configurado, HTML inline/no-store e URLs relativas, incluindo OpenAPI/docs. Ferramentas usam novos caminhos. Documentar teste de proxy local separado de Colab/Drive reais, sem declarar execução externa não realizada.

**CHG06-CA-08 — Evidências e entrega.** Dada implementação aprovada; Quando executar suíte integral, revisão de imports/estrutura, contratos e inspeção renderizada; Então registrar resultados reais, falhas/pulos/limites e mapeamento de critérios, preservando Constituição, ignore de AGENTS/material-apoio/DB e trabalho local não publicado. Não enfraquecer asserções de negócio para acomodar a nova arquitetura.

Rastreabilidade: RF-36/37; RNF-15; RF-01…RF-35 e RNF anteriores como regressão. CA-36 = CHG06-CA-01…04/08; CA-37 = CHG06-CA-05…08.

## Tarefas

- [x] **T-68** — Inventariar estrutura atual e criar/sincronizar CHG-06/README/Spec/Plan/Contracts/Tasks.
- [x] **T-69** — Autorização explícita “refatore” registrada em 24/12/2026 antes da refatoração.
- [x] **T-70** — Fixar inventário de referência do CHG-05 validado, operações/schemas e hashes; definir componentes por aplicação. Depende de T-69 e validação CHG-05.
- [x] **T-71** — Separar schemas, serviços, repositórios e utilitários compartilhados; preservar motor/capacidade/transações. Depende de T-70.
- [x] **T-72** — Extrair integrações, executor/erros/OpenAPI e routers por assunto; reduzir main à composição. Depende de T-71.
- [x] **T-73** — Mover template/recursos e extrair renderização inline; atualizar instalador Chart.js e consumidores de caminhos. Depende de T-69/T-70.
- [x] **T-74** — Atualizar imports de testes/ferramentas e documentação de execução local/Colab, mantendo factory/notebook e sem dependências novas. Depende de T-72/T-73.
- [x] **T-75** — Validar oito BDD, equivalência de contratos/dados/assets, regressão integral e inspeção nas cinco resoluções/proxy. Depende de T-74.
- [x] **T-76** — Registrar evidências e revisão local de privacidade/Constituição/diff para o usuário; sem commit/push. Depende de T-75.

## Evidências da entrega local

### Revisão de nomes dos repositórios — correção de T-71

Após identificar ambiguidade em `get_contas_account`/`list_contas_accounts`, o usuário confirmou a convenção proposta com “exatamente”. Correção de clareza dentro de RF-36: funções em português, com verbo e intenção da operação, sem sufixos do chamador (`work`, `get`, `read`, `publish_pipeline`) ou numerações artificiais. Exemplos: `buscar_conta_por_sessao_e_id`, `listar_contas_da_sessao`, `creditar_saldo_da_conta` e `listar_parcelas_do_contrato`. Diferenciar registro único, lista, projeção, agregação e escrita pelo significado real; MAX+1 será obter próxima sequência, não contar eventos. Atualizar todas as referências sem alterar argumentos, SQL, retornos, transações ou contratos. Comparar AST antes/depois com normalização exclusiva dos identificadores e executar regressão existente. Não cria requisito, migração ou publicação adicional; Constituição intacta.

[Validação CHG-06](../../validation/chg06.md): 90 testes aprovados, zero falhas/erros/pulos em 253,19s; oito critérios BDD verificados por testes incrementais e regressão. Inspeção renderizada em cinco resoluções, contrato OpenAPI idêntico à referência CHG-05, DDL e hashes de recursos preservados. [Guia da estrutura](../../app/README.md). Sem commit/push ou nova execução no Colab/Drive reais.

Revisão de nomes concluída: 68 funções e referências atualizadas em 27 arquivos; AST normalizada idêntica; **90 testes aprovados** em 263,10s, sem falhas/pulos. [Evidências da correção de T-71](../../validation/repository-names.md). Sem commit/push.
