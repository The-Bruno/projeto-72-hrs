# Constituição do produto

Versão inicial 1.0 · 24/12/2026 · Proposta para aprovação.

## C-01 — Propósito e evolução incremental

O produto inicia por um núcleo bancário demonstrativo simples, com dados integralmente fictícios e modelo relacional de clientes, contas, transações, chaves Pix, cartões e empréstimos/parcelas. A fase atual oferece apenas operações básicas explicitamente aprovadas. Funções das Resoluções BCB 601, 602 e 603 serão introduzidas individualmente em incrementos futuros; sua ausência nesta fase deve ficar clara. O protótipo não declara conformidade regulatória de produção.

## C-02 — Autonomia do cliente e independência de produtos

O cliente é titular dos produtos. Pode possuir zero, uma ou várias contas, bem como cartão de crédito ou empréstimo sem conta corrente. A conta de destino do empréstimo é opcional. Entrada e consultas básicas não solicitam preferências de ofertas ou autorizações de fontes ainda não implementadas. Consentimentos e regras específicas serão definidos antes das respectivas funções futuras.

## C-03 — Integridade das operações básicas

Valores financeiros são exatos, expressos em centavos no armazenamento e tratados com Decimal nos cálculos. Saldos e lançamentos conciliam; as operações de movimentação disponíveis (como Pix com saldo) respeitam estado da conta, saldo disponível e transações atômicas. A primeira fase não utiliza cheque especial nem aprova/contrata crédito novo. Consultar limite ou dívida cadastrada não cria uma nova concessão. Motor de risco, adequação e avaliação prospectiva pertencem aos incrementos que os introduzirem.

## C-04 — Privacidade absoluta

Contas, renda, reservas, saldos, destinatários e contratos são integralmente fictícios. Capturas reais e seus dados pessoais nunca podem entrar em código, banco, telas, documentação pública ou histórico Git. `material-apoio/` e `AGENTS.md` permanecem excluídos do versionamento. Apenas as cinco imagens limpas expressamente autorizadas podem integrar os ativos da aplicação.

## C-05 — Livro-razão e histórico da demonstração

O livro-razão registra as movimentações básicas e seu saldo posterior de forma consistente. Telemetria HTTP e histórico de inspeção são instrumentos técnicos, sem serem apresentados como evidências de guarda regulatória. Retenção regulatória, seus fundamentos e respectivos controles serão definidos antes das funções futuras que a exigirem.

O recomeço aprovado do CHG-30 permite excluir os registros exclusivamente fictícios do banco local de demonstração identificado nesse incremento e criar a base simples do zero, sem migração do legado. Essa exceção não autoriza apagar arquivos de outros projetos, dados reais ou backups externos. Na base simples, “Resetar Demo” restaura os dados sintéticos iniciais e limpa o histórico visual; não promete preservar o banco anterior nem simula retenção de cinco anos.

## C-06 — Modelo relacional simples

A fase inicial tem as dez tabelas do novo modelo aprovado: endereços, agências, clientes, tipos_contas, contas, chaves_pix, transacoes, cartoes_credito, emprestimos e parcelas_emprestimo. Referências são garantidas por chaves estrangeiras. Tabelas e serviços adicionais serão justificados por uma função solicitada; não antecipar Data Lake, camadas Medallion, fontes externas ou estruturas de avaliação de crédito.

## C-07 — APIs claras e observabilidade verdadeira

APIs versionadas em `/api/v1/*`, DTOs tipados e OpenAPI 3.0 descrevem as operações disponíveis. A resposta usa envelope pequeno com dados, erro e metadados; blocos regulatórios ausentes não são simulados. Endpoints chamam outros endpoints por HTTP real quando há dependência de negócio; referências relacionais não exigem uma chamada por tabela. Raio-X e Fluxo mostram requisições efetivas, respostas e relações de origem/destino, sem transformar funções locais ou SQL em endpoints fictícios.

## C-08 — Experiência e fidelidade

Um quadro branco central reúne smartphone Android, Raio-X e fluxograma. O login Banestes é o ponto inicial; somente a Home pós-login usa topo azul, e as demais telas usam topo branco. Identidades Banestes/Sicoob e composição das referências orientam o visual, sempre com dados fictícios, legibilidade, acessibilidade e navegação previsível.

## C-09 — Execução reproduzível e stack

A demonstração deve executar integralmente no Google Colab: Python, FastAPI, Pydantic, Uvicorn, SQLite, HTML/CSS/JavaScript e Chart.js. A interface deve suportar o proxy Colab com recursos inline/base64, URLs relativas e ausência de cache da página. Persistência opcional no Drive, reinicialização controlada e testes reproduzíveis fazem parte da entrega.

## C-10 — Governança, qualidade e histórico

Nenhuma entrega será validada sem evidência de conversa com Jurídico/Compliance, Risco, Produtos, CRM, TI/Open Finance e UX, preservando seus respectivos “De acordo”. Requisitos, critérios BDD, contratos e testes devem ser rastreáveis. Git e Angular Conventional Commits devem separar a evolução documental da implementação para revisão, apresentação e transferência entre squads.
