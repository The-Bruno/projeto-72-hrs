# Organização da aplicação

CHG-28: `infrastructure/audit/policy.py` define eventos/fundamentos explícitos; `evidencias.py` minimiza documentos, distingue criação/referência e projeta prazo efetivo por marcos append-only. Ausência de obrigação não muda a classificação transacional ou os controles do executor. `audit_marcos_retencao`, da Auditoria, vincula consultas SCR à autorização usada sem alterar a prova original. Migração6 conserva checksums/histórico. [Matriz, metadados e limites](../docs/auditoria-regulatoria.md).

CHG-27: `#offer-notice` é um diálogo local no smartphone, separado dos modais do apresentador. Entrada usa preferencias_pendentes; fechamento não grava consentimento, faz HTTP ou altera o Fluxo. Tela ao fundo/FAB ficam inert enquanto o aviso está aberto, mantendo Android disponível. `phoneContext` vincula continuações à sessão/conta/tela/revisão/geração; `go()` encerra aviso e invalida respostas tardias. `initialPreferencesReady()` guarda entradas de crédito até a escolha inicial, mantendo recusa salva e Pix com saldo. Continuar reutiliza GET/formulário/PUT existentes; confirmação volta ao início sem concessão automática. [Escopo e BDD](../sdd/changes/CHG-27-popup-inicial-preferencias-de-ofertas.md).

CHG-26: a Home usa oito atalhos funcionais em grade 4×2 e reutiliza as ações de Pix, preferências e seis produtos. O FAB fica fora do contêiner rolável, em faixa reservada acima da navegação Android; aparece somente na Home. Menu contém apenas Saque FGTS, mantendo o catálogo compartilhado das sete modalidades. `#json-panels` reserva a altura disponível; medição local distribui partes iguais aos cards longos e cede a sobra dos curtos. Recalcular em seleção/resize/fontes preserva payload e posição de scroll, sem HTTP. `caminho_alteracao` passa a Início → Preferências de Ofertas, sem alterar schemas/regras. [Escopo e BDD](../sdd/changes/CHG-26-atalhos-home-menu-fgts-e-json-adaptativo.md).

CHG-25: o menu **Opções** concentra as sete ações, começando pelo Histórico da sessão. `#open-history` abre o mesmo snapshot local de até 200 chamadas; seleção inspeciona JSON sem novo HTTP/auditoria/Fluxo. Fechar reexibe o item e devolve o foco quando nenhum outro modal estiver ativo. Reset bem-sucedido limpa coleção/contador local e ignora respostas identificadas da sessão anterior; evidências do SQLite são preservadas. HTML/CSS/JS continuam inline. [Escopo e BDD](../sdd/changes/CHG-25-historico-no-menu-opcoes.md).

`main.py:create_app` cria um FastAPI, um SQLite e um cliente HTTP assíncrono. `bootstrap.py` compõe serviços independentes: nenhum deles recebe o objeto de outro serviço. O Uvicorn atende as chamadas encadeadas pela mesma porta. O cliente TCP abre no lifespan e fecha no shutdown; importar módulos não inicia banco, rede ou servidor.

CHG-17: FastAPI0.168.5/Starlette1.11.2 e HTTPX2 2.18.2, com Pydantic2.10.4. A inspeção usa contextos de rota para conservar prefixos de routers incluídos. Query usa Annotated preservando validação/defaults. JSONResponse permanece no executor para manter status, headers, auditoria e recibos idempotentes. Não há mudança de DDL ou proprietário de tabelas. [Instalação e skill](../docs/atualizacao-fastapi.md).

| Local | Responsabilidade |
| --- | --- |
| `modules/emprestimos/` | Coordenação de simular/contratar/listar por HTTP; sem repository. |
| `modules/operacoes_bancarias/` | Contas, instituições, simulações/contratos/parcelas de empréstimo e registro exclusivo de pagamentos Pix. |
| `modules/cartoes/` | Política, cartão, limite, simulações/reservas e operações/parcelas próprias do cartão no Pix. |
| `modules/consentimentos/` | Preferências, versões, carência e autorização de fontes. |
| `modules/motor_credito/` | Produtos, taxas, regras, fit e cotação/pro-forma. |
| `modules/painel_dividas/` | Bronze/Silver/Gold, cache, catálogo e deduplicação. |
| `modules/ofertas/`, `modules/pix/` | Ofertas/notificações e consultas/coordenação Pix, respectivamente. |
| `modules/fontes_externas/` | Open Finance/SCR/Sicoob simulados e snapshots fictícios. |
| `modules/entrada.py` | Fachada de entrada que compõe conta e preferências por HTTP. |
| `infrastructure/http/` | Transporte TCP, tickets efêmeros, execução/exclusão raiz, contexto e documentação técnica. |
| `infrastructure/persistence/` | Conexão/unidade de trabalho, DDL, backup, bootstrap administrativo e guarda de propriedade. |
| `infrastructure/audit/`, `idempotency/`, `tracing/`, `demo/` | Evidências, recibos, chamadas HTTP e sessões/reset/saúde. |
| `api/` | Dependências FastAPI, erros, documentação e OpenAPI 3.0.3. |
| `shared/` | Contratos comuns, erros e cálculos puros. |
| `engine/resultados.py` | Resultado financeiro imutável, sem código HTTP. |
| `schemas/`, `storage/database.py`, `services/context.py` | Reexports de compatibilidade; não contêm implementação de negócio. |
| `web/`, `templates/`, `static/` | HTML e CSS/JS/imagens/fontes/Chart.js organizados e embutidos na resposta. |

Cada módulo reúne `router.py`, `schemas.py`, `service.py`, `clients.py` e seu `repository.py` quando possui tabelas. As dependências bancárias e sua ordem estão nos clientes do próprio coordenador; infraestrutura não calcula risco nem coordena políticas bancárias. Repositories usam SQL parametrizado e tabelas do próprio proprietário. Não há `Core`, herança transversal ou JOIN do Painel com contratos/contas de outro módulo.

```mermaid
sequenceDiagram
    participant App
    participant Emp as Empréstimos
    participant Cons as Consentimentos
    participant Op as Operações Bancárias
    participant Painel as Painel de Dívidas
    participant Motor as Motor de Crédito
    App->>Emp: POST /emprestimos/simular
    Emp->>Cons: POST /consentimentos/avaliar
    Emp->>Op: GET /operacoes/contas/{id}/contexto
    Emp->>Painel: GET /capacidades/painel-dividas/{id}
    Note over Painel: Obtém autorização, regras e fontes por APIs; cache evita novas fontes.
    Emp->>Motor: POST /motor/avaliacoes
    Emp->>Op: POST /operacoes/simulacoes/registrar
    Emp-->>App: HTTP 200; consultar dados.aprovada e motivos
```

Veja todas as rotas em `/docs`. O endpoint solicitado pelo usuário, `/api/v1/emprestimos/simular`, está em `modules/emprestimos/router.py`; sua coordenação está em `service.py`/`clients.py`, a decisão em `modules/motor_credito/` e o registro em `modules/operacoes_bancarias/`.

O padrão interno é `http://127.0.0.1:8000`. Para outra porta, configure `BANESTES_INTERNAL_BASE_URL` antes de iniciar o Uvicorn e use a mesma porta no servidor. O destino aceita somente HTTP loopback com porta explícita; Host, URL pública e proxy Colab não o determinam. Não há ASGITransport. Conexão/escrita/pool têm limite de 1s, leitura de dependência até 5s e orçamento raiz de 15s, incluindo espera de exclusão. Profundidade máxima de oito chamadas, ciclos recusados e mutações sem retry automático.

Tickets de uso único vinculam chamador/destino/método/conta/sessão/pai à execução. Comprovantes são snapshots dos DTOs na mesma execução e não são publicados no browser/trace. Não constituem autenticação bancária de produção. Os módulos compartilham implantação e permissões físicas do SQLite; a propriedade é lógica e testada. [Manifesto histórico de27 tabelas](../sdd/changes/CHG-12-propriedade-tabelas.json) + [evolução para35 tabelas de domínio/infraestrutura](../sdd/changes/CHG-23-propriedade-tabelas.json), além da tabela interna sqlite_sequence.

A raiz de domínio possui exclusão exclusiva; filhos com ticket legítimo herdam a execução sem readquirir o lock. Nenhuma transação permanece aberta durante `await` de HTTP. Operações Bancárias grava contrato/parcelas/consumo/saldo/Pix, evidência raiz e resposta idempotente na mesma transação. Empréstimos mantêm esse recibo financeiro atômico; o Motor vincula a reserva à dívida comprovada. Cartão usa uma saga persistida em Pix: reserva Motor/Cartões, registra o Pix em Operações, confirma operação/parcelas em Cartões e vincula capacidade. As transações são próprias de cada owner; não se afirma uma transação distribuída única. Se a entrega se perde, o recibo durável da mesma chave prevalece; resultado incerto retorna 503 `RESULTADO_A_CONFIRMAR`, sem guardar esse erro transitório como resultado definitivo.

O DDL histórico da versão1 permanece intacto em `infrastructure/persistence/schema.sql`. CHG-22/23 usa migrações versionadas em `migrations_sql/`, com backup administrativo, transação/rollback e conferência de históricos/FKs. Pix admite CARTAO; Silver deixa de exigir vínculo exclusivo com o catálogo de empréstimos, para conservar a natureza própria do cartão. Bootstrap/reset são exceções administrativas com lista fechada e entradas de seed dos proprietários. Evidências append-only, seus hashes e replays antigos permanecem. Na repetição, o JSON idempotente preserva os metadados originais; o header `X-Call-ID` e a consulta da interação identificam a nova tentativa real.

O Fluxo usa somente eventos `HTTP_CALL_V1` do transporte: identificador por tentativa, pai, serviços, método/path, início, estado, status HTTP e duração. Não projeta funções, SQL, nós, auditoria ou camadas Medallion como chamadas. Esses detalhes permanecem no JSON, regras, evidências e smartphone. Um clique pode originar várias raízes na mesma interação. Polling, bootstrap, Ferramentas e inspeções não substituem a interação; ações locais sem HTTP deixam zero cards. O intervalo visual de 120ms não atrasa APIs; movimento reduzido revela imediatamente. Selecionar um card mostra Request/Response no Raio-X sem reexecutar a chamada.

As fontes são fictícias mesmo com transporte TCP real. Simulação concluída continua 200 inclusive NEGADO; efetivação recusada 422; autorização obrigatória ausente 403; conflito 409; indisponibilidade 503. Thresholds continuam configuráveis e demonstrativos. Contratar sempre reavalia dívidas atuais, inclusive após Sicoob.

GET `/` embute CSS/JS/Chart.js/Nunito/imagens autorizadas com `Cache-Control: no-store`. URLs do browser permanecem relativas ao prefixo Colab. O notebook mantém quatro células principais e uma porta; a versão local só chega ao Colab após publicação autorizada. O CHG-12 não muda fontes, dimensões ou CSS do CHG-10: telefone 300×624, legibilidade e rolagem preservadas.

## Fluxogramas por cenário

Com o servidor local aberto, acesse **Ferramentas → Fluxogramas por cenário**.
Escolha uma jornada para a prévia, marque os cenários que deseja incluir e use
**Baixar PDF paisagem**. As páginas são A3, vetoriais, com fonte incorporada
e texto mínimo11pt. “Selecionar todos” inclui as13 histórias e um sumário.
Use zoom/Ajustar, paginação e setas do teclado na área de prévia para explorar.

Os resultados são projeções educativas com premissas fictícias controladas pelo
servidor. Consultar/exportar não realiza empréstimo/Pix, não altera preferências,
notificações ou evidências e preserva o Fluxo em tempo real da interação atual.
Documentação não possui tabelas: consulta o inventário de contratos e a avaliação
didática do Motor por HTTP; o Motor reutiliza o cálculo financeiro existente.
Comprovantes educacionais são recusados pelas operações financeiras.

A dependência adicional é `reportlab==4.4.10`, instalada com o requirements.txt
existente. O Colab mantém a instalação na primeira célula e todos os recursos
inline. Alterações locais só estarão no clone do Colab após publicação autorizada.
Validação e limites: `validation/chg13.md`. Sem nova aprovação regulatória ou das áreas.


## Coordenação do cartão no Pix

Cartões possui seis tabelas; Motor é owner de `motor_reservas_capacidade`; Pix é owner de `pix_financiamentos_fluxos`. A API de consentimentos distingue finalidade CARTAO_PIX das sete modalidades de empréstimo. Card contextos e comandos internos usam comprovantes operacionais emitidos na execução atual; recuperação obtém comprovantes novos, sem reutilizar tokens efêmeros de outro processo.

Repetição do mesmo comando202 consulta novamente o andamento, sem armazenar pendência como resultado final permanente. Outro corpo/rota/conta com a mesma chave é409. Operações expõe resultado por consulta; ausência não é definitiva enquanto houver comando financeiro em execução. Cartão já pago deve concluir; somente ausência comprovada permite compensação. Capacidade considera reservas ainda não observadas no Gold e reconhece vínculos canônicos/referência da simulação para não duplicar compromissos durante recuperação.

O Painel consulta Cartões por HTTP e agrega essas exposições à fonte CORE_BANESTES, mantendo três fontes Bronze. Produto/natureza CARTAO_PIX não cria uma oitava modalidade de ofertas. Cronogramas/projeções de Core e Sicoob são filtrados por instituição, evitando duplicação de parcelas futuras.

[Jornadas, contratos e limites](../docs/pix-instrumentos.md). O monólito usa um worker e uma porta; compartilhamento físico do SQLite permanece uma limitação explícita, com ownership lógico testado. Não foram alteradas dependências ou a fábrica exigida pelo Colab.


## Apresentação de causalidade — CHG-24

A marca horizontal é composta por SVG local com o PNG original incorporado e uma dobra verde localizada, resolvida inline por web/rendering.py. Os PNGs originais ficam intactos. No JS, projectHTTPFlow distingue cards e relações validadas por call_id/parent_call_id/contexto; drawFlowConnections desenha SVG somente para pai e filho representados, sem linha por adjacência. Trilhos laterais, setas e descrições acessíveis mostram a invocação, enquanto badges mantêm o status. ResizeObserver/reveal/reconcile atualizam coordenadas do conteúdo rolável, sem refazer cards ou solicitar outra API; clearFlow/beginFlow descartam observações/timers da geração anterior. Fontes e largura dos cards preservadas. [Evidências](../validation/chg24.md).
