# CHG-30 — Recomeço do núcleo bancário com o modelo simples

**Aprovado explicitamente pelo usuário: “Aprovado”, incluindo os seis ajustes constitucionais e a reconstrução local delimitada.** O usuário autorizou concluir autonomamente, reiniciar o servidor se necessário e mostrar um print local ao final.

Fonte: `material-apoio/novo-modelo.md`, consultado localmente, sem copiar ou versionar a pasta privada. O objetivo é substituir o núcleo atual por uma base pequena, testável pelo usuário, e acrescentar depois uma função por incremento. Os CHGs anteriores continuam como histórico; não são uma lista de funcionalidades a reimplementar nesta rodada.

## 1. Primeira entrega e limites

| Entra nesta entrega | Fica para um próximo pedido |
| --- | --- |
| Login/seletor demonstrativo de cliente e conta; Home com saldo/extrato. | Autenticação bancária real, senhas, cadastro/edição/exclusão pela interface. |
| Depósito, saque e Pix com saldo entre contas fictícias deste banco. | Cheque especial em uso, rendimento automático, estorno, Pix externo/agendado/saque/troco. |
| Consulta de chaves Pix, identificação e confirmação do destinatário. | Cadastro/portabilidade de chaves, consulta de chaves reais ou diretório externo. |
| Consulta de cartões e respectivos limites. | Compras, faturas, cartão no Pix, reservas/sagas ou alteração de limite. |
| Consulta de empréstimos previamente cadastrados e de suas parcelas. | Simular/contratar novos empréstimos, pagar parcelas e novas modalidades. |
| Raio-X e Fluxo com chamadas HTTP reais; histórico local. | Motor de decisão, ofertas/consentimentos, Resoluções 601/602/603, SCR/Open Finance, Sicoob, Medallion e PDFs/cenários regulatórios. |

Entrar no app não solicita preferências de ofertas, não consulta fontes externas e não calcula elegibilidade. Um cliente sem conta pode entrar e consultar seu cartão/empréstimo. Os campos de cheque especial/rendimento permanecem no modelo, sem ativar essas funções. Não criar CRUD completo para cada tabela.

## 2. Banco e estrutura simples

DDL proposto completo em [CHG-30-modelo.sql](CHG-30-modelo.sql): **exatamente dez tabelas de domínio**, sem tabelas herdadas de sessões, motor, consentimentos, auditoria regulatória, pipeline, reservas ou comprovantes. Não usar `AUTOINCREMENT`, evitando tabela auxiliar de sequência. Versão estrutural via `PRAGMA user_version`, sem tabela adicional.

IDs são inteiros positivos; datas/horas são texto ISO em UTC. Nomes/atributos seguem o documento-fonte. Valores monetários são INTEGER em centavos no SQLite e Decimal no Python. REST usa strings de reais com duas casas, como `"100.00"`; não há cálculo monetário por float. `taxa_juros_mensal` é inteiro escalado por 10.000 no SQLite; `300` representa `"0.0300"`, isto é, 3% a.m. Não aplicar cálculo novo de juros nesta entrega.

O cliente é titular da conta, do cartão e do empréstimo. Ter conta é opcional; `emprestimos.id_conta_destino` aceita NULL. Endereço, agência e tipo de conta são referências relacionais, não serviços HTTP independentes. Saldo e extrato conciliam; cada operação financeira grava os lançamentos e os saldos na mesma transação SQLite.

Arquitetura prevista: uma fábrica FastAPI, uma porta, um SQLite; DTOs, persistência, operações bancárias diretas e transporte/trace HTTP. Reutilizar apresentação/recursos atuais. Não recriar camadas de proprietários, comprovantes assinados, herança entre casos de uso, registradores genéricos ou serviços por tabela. Uma função simples pode consultar suas tabelas diretamente; uma dependência bancária entre endpoints passa por HTTP real quando indicada nos contratos.

## 3. Requisitos e critérios

| ID | Resultado esperado |
| --- | --- |
| RF-82 | Substituir explicitamente o banco/endpoints legados pela base de dez tabelas e pelo inventário REST fechado. |
| RF-83 | Selecionar cliente/conta e consultar cadastros, incluindo cliente sem conta e cliente com várias contas. |
| RF-84 | Consultar saldo/extrato e efetuar depósito/saque com valores exatos, estado válido e atomicidade. |
| RF-85 | Consultar destinatário e efetuar Pix com saldo entre contas fictícias, com débito/crédito vinculados. |
| RF-86 | Consultar cartão/limites e empréstimo/parcelas por cliente, com independência de conta. |
| RF-87 | Mostrar apenas HTTP iniciado de verdade, com pai/filho real, Request/Response e histórico de inspeção. |
| RF-88 | Preservar visual/legibilidade e Colab de quatro células, adaptando as telas à base simples. |
| RNF-35 | Centavos, FKs/checks, transações e tratamento explícito de falha; sem retry automático de mutações. |
| RNF-36 | Dados exclusivamente fictícios, material privado ignorado e exclusão restrita aos arquivos autorizados. |
| RNF-37 | OpenAPI 3.0.3, DTOs tipados, envelope pequeno e observabilidade em memória, sem ampliar a modelagem. |
| RNF-38 | Critérios BDD e revisão pelo usuário antes de iniciar cada nova função/integração regulatória. |

### BDD da nova base

1. **CA82-01 — Base substituída.** Dado o pacote aprovado; Quando iniciar a base nova; Então existirão somente as dez tabelas previstas e as rotas do inventário novo; rotas legadas removidas não continuarão ativas por reexports, routers ou chamadas da interface.
2. **CA82-02 — Exclusão delimitada.** Dado o banco fictício local e um arquivo de banco não relacionado; Quando executar a reconstrução autorizada; Então recriar somente o alvo validado, sem apagar o outro arquivo, arquivos privados, documentação ou backups externos; a base nova não restaura automaticamente o banco antigo.
3. **CA83-01 — Cliente e produtos.** Dados clientes com zero, uma e várias contas; Quando consultar seus produtos; Então listar apenas os respectivos registros, admitindo cartão e empréstimo sem conta e empréstimo com destino NULL; FK órfã é recusada.
4. **CA83-02 — Entrada básica.** Dado cliente fictício ativo; Quando entrar e escolher sua conta; Então mostrar seus dados/saldo, sem preferências, motor ou fontes externas; cliente sem conta acessa seus produtos; cliente ausente retorna 404 e cadastro bloqueado não entra.
5. **CA84-01 — Saldo e extrato.** Dados lançamentos iniciais e novas movimentações; Quando consultar conta/extrato; Então o saldo equivale à soma de créditos menos débitos concluídos e cada lançamento mantém seu saldo posterior; ordenar por data/id decrescentes.
6. **CA84-02 — Depósito e saque.** Dada conta ativa; Quando depositar ou sacar um valor positivo com até dois decimais; Então registrar exatamente os centavos e o saldo posterior; Quando valor for inválido, conta estiver bloqueada ou saldo for insuficiente; Então recusar sem alterar saldo/extrato. Não usar cheque especial.
7. **CA84-03 — Atomicidade e concorrência.** Dadas duas retiradas que juntas excedem o saldo; Quando concorrerem; Então aprovar somente o que o saldo comportar; Dada falha na segunda gravação de um Pix; Quando efetivar; Então reverter todos os saldos/lançamentos, sem débito isolado.
8. **CA85-01 — Destinatário.** Dada chave fictícia ativa; Quando consultá-la; Então mostrar nome e conta destinatários antes da confirmação; chave inexistente/inativa retorna 404 e não é cadastrada automaticamente. A consulta não movimenta valores.
9. **CA85-02 — Pix com saldo.** Dados origem ativa, destinatário conferido e saldo suficiente; Quando confirmar o Pix; Então criar um débito e um crédito com mesmo identificador fim-a-fim e valor, na mesma transação; Conta de destino alterada desde a conferência, origem igual ao destino ou saldo insuficiente impedem a transferência.
10. **CA86-01 — Produtos somente leitura.** Dado cliente com cartões/empréstimos; Quando consultar limites e parcelas; Então apresentar os registros sem criar compra, fatura, contrato ou liberação; consultas de produto de outro cliente são recusadas pelo contexto demonstrativo. Não oferecer botões de contratação ainda ausente.
11. **CA87-01 — Encadeamento real.** Dado Entrar ou Confirmar Pix; Quando executar; Então o Fluxo mostra o endpoint raiz e somente seus filhos HTTP reais, na ordem/parentesco capturados; operações locais, SQL, inspeção e polling não viram cards. Captura não pode alterar o resultado bancário.
12. **CA88-01 — Interface e Colab.** Dadas as resoluções já suportadas; Quando usar a base no app/Colab; Então manter fontes, cores, navegação Android, colunas legíveis e recursos inline/URLs relativas; botões removidos não fazem chamadas antigas e o notebook não reintroduz o banco legado.
13. **CA88-02 — Validação incremental.** Dado o conjunto novo; Quando executar a suíte; Então todos esses critérios terão resultados reais e nenhuma expectativa antiga de ofertas/risco será contada como aceite da nova base; o usuário testa esta entrega antes de outra função ser adicionada.

## 4. Dados iniciais pequenos e determinísticos

- Clientes sintéticos: Carlos Demo (1), Mariana Demo (2) e Pedro Demo (3); um endereço fictício compartilhado e uma agência demonstrativa 900. Sem renda, reserva, flag de vulnerabilidade ou rótulo de risco, que não existem no modelo-fonte.
- Tipos CORRENTE (1) e POUPANCA (2). Carlos tem contas 1/corrente e 2/poupança; Mariana, conta 3/corrente; Pedro não tem conta. Contas com valores R$1.000, R$500 e R$2.000 respectivamente, sem cheque especial em uso.
- Chaves de e-mail `.invalid` para as contas corrente de Carlos/Mariana, apropriadas a Pix local. CPFs e contatos do seed são marcadores sintéticos, sem consulta/validação em cadastro externo.
- Cartões de Carlos e Pedro com limites fictícios disponíveis; nenhum número completo, compra ou fatura.
- Dois empréstimos históricos de R$300/3 parcelas de R$100, taxa zero: Carlos com conta de destino 1 e Pedro com destino NULL. Sem cálculo de produto/fit. Vencimentos a partir da data de bootstrap, por meses-calendário.
- A conta 1 inicia com depósito de R$700 + crédito histórico do empréstimo de R$300; as demais têm depósito inicial do saldo integral. Extrato e saldo já conciliam no seed. O empréstimo de Pedro não fabrica movimentação de uma conta inexistente.

## 5. Contratos e apresentação

Inventário completo, DTOs/envelope e encadeamentos em [04-contracts.md — CHG-30](../04-contracts.md#chg-30--contratos-propostos-para-a-base-simples). São **14 operações de negócio e três técnicas**, além de página/docs/OpenAPI. Não adicionar rotas genéricas de “contexto” ou rotas internas que dupliquem a mesma operação pública.

Preservar quadro, fontes, marca, telefone e Raio-X/Fluxo da versão local, sem redesenhar o layout. Home/Menu passam a oferecer somente funções da primeira entrega. Saem os atalhos de ofertas, preferências, crédito novo e Painel regulatório; o app Sicoob fica fora desta base de um banco. Imagens/fontes existentes permanecem, sem recópia de capturas. Formulários de depósito/saque e consulta de produtos reutilizam os componentes visuais atuais.

## 6. Troca destrutiva aprovada e executada localmente

1. Preservar o trabalho de código/documentação já existente e registrar uma referência recuperável antes de removê-lo da execução. Não usar reset/clean/checkout para descartar alterações locais anteriores.
2. Parar o servidor da demo e fechar conexões. Resolver e conferir o caminho do alvo local: **`C:\meus-projetos\desafio-codex\runtime\simulador.db`**, atualmente existente. Somente esse arquivo e seus sidecars `-wal`, `-shm`, `-journal` podem ser excluídos nesta reconstrução local; não excluir a pasta runtime recursivamente.
3. Não migrar/importar saldos, contratos, consentimentos ou evidências legados. A exclusão dos registros fictícios desse banco é parte do recomeço solicitado e da exceção constitucional proposta.
4. Criar a base simples e seed; impedir que migrações, restores e inicializadores antigos recriem tabelas/rotas removidas. Ao detectar schema legado em outro caminho, informar incompatibilidade sem apagá-lo automaticamente.
5. Arquivos de teste, bancos de outros projetos, backups e Google Drive ficam fora da exclusão. A atualização/destruição de uma base Colab/Drive exige alvo identificado em sua própria execução; o notebook não apaga nem restaura silenciosamente esses arquivos.

## 7. Constituição e evolução

A Constituição anterior exigia componentes que saíram desta fase e vedava apagar o histórico da demo. A substituição pontual de **C-01/C-02/C-03/C-05/C-06/C-07** foi aprovada explicitamente e aplicada conforme [CHG-30-constituicao-proposta.md](CHG-30-constituicao-proposta.md). C-04/C-08/C-09/C-10 foram preservados integralmente. Privacidade, identidade visual, stack e governança permanecem.

A aprovação deste pacote substitui a aplicação obrigatória das funções regulatórias anteriores nesta fase, sem declarar sua implementação futura. Cada nova função recebe objetivo/contrato/BDD pequeno, aceite e implementação próprios, seguida do teste do usuário. Esta nova base foi entregue localmente para teste do usuário, sem publicação remota nesta rodada.

## 8. Tarefas ordenadas

- [x] **T-265** — Ler modelo/estado local, delimitar primeira entrega e preparar CHG-30, DDL, REST e referências nas bases.
- [x] **T-266** — Receber aprovação explícita do pacote, inclusive exclusão delimitada e texto constitucional proposto.
- [x] **T-267** — Aplicar somente os ajustes constitucionais aprovados; preservar baseline recuperável e inventariar consumidores a remover.
- [x] **T-268** — Recriar o banco local autorizado com dez tabelas/seed, sem importar o legado.
- [x] **T-269** — Substituir routers/DTOs/operações pelo inventário mínimo; manter apenas encadeamentos de negócio necessários.
- [x] **T-270** — Conectar telas básicas e trace HTTP; remover acesso visual às funções adiadas.
- [x] **T-271** — Adaptar notebook/bootstrap para a base nova sem restauração silenciosa do legado.
- [x] **T-272** — Executar os 13 BDD, integridade/precisão/concorrência, OpenAPI e inspeção de UI/HTTP.
- [x] **T-273** — Registrar resultados, conferir privacidade e separar commits SDD/implementação quando autorizado.
- [x] **T-274** — Entregar a base para teste do usuário; aguardar pedidos individuais antes de ampliar funções.

Ordem: T-265 → aprovação T-266 → T-267/268 → T-269/270/271 → T-272/273 → T-274. Tarefas antigas incompatíveis ficam históricas após aprovação; não executar publicações ou funcionalidades pendentes de CHGs anteriores como parte deste recomeço.

## 9. Verificação documental anterior à implementação

DDL executado exclusivamente em SQLite `:memory:`: dez tabelas, 83 atributos com nomes/ordem iguais ao modelo-fonte, integridade/FKs válidas. Cliente sem conta com cartão/empréstimo, empréstimo com destino NULL e cliente com duas contas foram aceitos. Valor monetário fracionário no armazenamento, FK órfã, limite disponível superior ao total e parcela duplicada foram recusados. Inventário reconciliado: 17 rotas e 13 BDD. Isso valida o desenho, não executa os BDD da aplicação futura.

Hashes do banco local e de `01-constitution.md` foram comparados antes/depois e permaneceram idênticos. Somente documentos SDD foram criados/atualizados; não houve exclusão de banco, alteração de endpoints, commit ou push nesta etapa.

## 10. Entrega implementada após aprovação

Base simples reconstruída localmente; 23 testes aprovados, zero falhas/pulos, incluindo 13 aceites, seis jornadas renderizadas e quatro verificações Colab/backup. Servidor local reiniciado na porta 8000 e print solicitado capturado em artifacts/chg30/tela-final.png. Baseline recuperável em baseline/chg30-antes. [Evidências e limites](../../validation/chg30.md). Entrega técnica concluída para teste do usuário, sem publicação remota ou novas funções BCB.
