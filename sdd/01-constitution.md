# Constituição do produto

Versão inicial 1.0 · 24/12/2026 · Proposta para aprovação.

## C-01 — Propósito e proteção financeira

O simulador deve tornar visíveis as jornadas de transparência de dívidas, controle de ofertas e crédito no Pix associadas às Resoluções BCB 601, 602 e 603. Deve distinguir obrigações confirmadas, políticas internas demonstrativas e simplificações de protótipo. Valores de referência e interpretações dependem de validação de Compliance/Jurídico e Risco; a aplicação não declara conformidade de produção.

## C-02 — Autonomia, consentimento e adequação

Preferências de ofertas são granulares para sete modalidades; crédito no Pix exige escolha específica. Nenhuma opção começa marcada. Revogar é tão acessível quanto consentir. A consolidação externa exige consentimento explícito. Oferta ativa e crédito solicitado devem ter contexto de decisão identificável, com explicação amigável e evidência da política aplicada.

## C-03 — Decisão explicável e prospectiva

Nenhuma aprovação resulta apenas do rótulo de perfil. O motor deve avaliar governança, vulnerabilidade e adequação, com parâmetros versionados e persistidos. Toda nova operação deve considerar parcelas consolidadas atuais mais a nova parcela e demonstrar Antes → Depois, capacidade residual e parcela máxima segura. Clientes vulneráveis não recebem dinheiro novo na política deste protótipo. A falha de dados essenciais não autoriza concessão silenciosa.

## C-04 — Privacidade absoluta

Contas, renda, reservas, saldos, destinatários e contratos são integralmente fictícios. Capturas reais e seus dados pessoais nunca podem entrar em código, banco, telas, documentação pública ou histórico Git. `material-apoio/` e `AGENTS.md` permanecem excluídos do versionamento. Apenas as cinco imagens limpas expressamente autorizadas podem integrar os ativos da aplicação.

## C-05 — Evidências regulatórias e retenção fundamentada

Somente procedimentos com fundamento regulatório identificado produzem evidências de guarda obrigatória. Cada tipo de evidência deve identificar sua finalidade, conteúdo necessário, fundamento, prazo mínimo e marco de contagem; o prazo de cinco anos não se aplica automaticamente a chamadas HTTP, acessos ou navegação. As evidências preservam UUID, correlação, UTC, integridade SHA-256 e histórico append-only. Marcos posteriores exigidos pela norma, como a última consulta ao SCR, devem ser vinculados sem reescrever a prova original. Reiniciar ou atualizar a demonstração não apaga nem reescreve evidências. Retenção lógica no SQLite deve ser apresentada com seus limites de armazenamento e persistência, sem promessa de inviolabilidade física do Colab. Nenhuma eliminação automática decorre apenas do vencimento de uma data de referência.

## C-06 — Capacidade corporativa de dados

O Painel de Dívidas é capacidade reutilizável por canais, risco e ofertas. Core, Open Finance e SCR simulados alimentam Bronze, normalização/deduplicação Silver e camada semântica Gold, fonte única das métricas usadas pelo app e motor. Linhagem, temporalidade, qualidade e versão devem acompanhar a informação; um contrato sobreposto não pode ser contado duas vezes.

## C-07 — Interoperabilidade e observabilidade

APIs internas são versionadas em `/api/v1/*`; integrações externas simuladas, em `/external/*`. Contratos tipados e OpenAPI 3.0 devem sustentar integração entre squads sem acoplamento à interface ou às tabelas. Envelope comum contém auditoria, decisão e arquitetura de dados, inclusive em recusas. Smartphone, Raio-X e fluxograma devem mostrar o mesmo evento e correlação, identificando explicitamente as APIs externas.

## C-08 — Experiência e fidelidade

Um quadro branco central reúne smartphone Android, Raio-X e fluxograma. O login Banestes é o ponto inicial; somente a Home pós-login usa topo azul, e as demais telas usam topo branco. Identidades Banestes/Sicoob e composição das referências orientam o visual, sempre com dados fictícios, legibilidade, acessibilidade e navegação previsível.

## C-09 — Execução reproduzível e stack

A demonstração deve executar integralmente no Google Colab: Python, FastAPI, Pydantic, Uvicorn, SQLite, HTML/CSS/JavaScript e Chart.js. A interface deve suportar o proxy Colab com recursos inline/base64, URLs relativas e ausência de cache da página. Persistência opcional no Drive, reinicialização controlada e testes reproduzíveis fazem parte da entrega.

## C-10 — Governança, qualidade e histórico

Nenhuma entrega será validada sem evidência de conversa com Jurídico/Compliance, Risco, Produtos, CRM, TI/Open Finance e UX, preservando seus respectivos “De acordo”. Requisitos, critérios BDD, contratos e testes devem ser rastreáveis. Git e Angular Conventional Commits devem separar a evolução documental da implementação para revisão, apresentação e transferência entre squads.
