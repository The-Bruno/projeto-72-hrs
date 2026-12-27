# Revisão dos nomes dos repositórios — CHG-06 / T-71

O usuário confirmou a convenção proposta com “exatamente”. Correção de clareza de RF-36, documentada antes das alterações; sem mudança de escopo, banco ou contrato público.

Foram renomeadas **68 funções**, com atualização das definições e chamadas em **27 arquivos**. Não permanecem referências aos nomes antigos no código da aplicação. Exemplos:

| Nome anterior | Nome por intenção |
| --- | --- |
| get_contas_account | buscar_conta_por_sessao_e_id |
| list_contas_accounts | listar_contas_da_sessao |
| update_contas_create_contract | creditar_saldo_da_conta |
| list_parcelas_credito_get | listar_parcelas_do_contrato |
| get_pix_destinatarios_query | buscar_destinatario_pix_por_chave |
| count_trace_eventos_write | obter_proxima_sequencia_da_correlacao |

Aplicados verbos buscar/listar/consultar para leituras, contar/agrupar para agregações e verbos de escrita que descrevem o efeito real. Removidos sufixos do chamador e numerações artificiais. A consulta MAX+1 obtém a próxima sequência; seu nome não sugere contagem.

A AST de cada arquivo foi comparada antes/depois, normalizando exclusivamente os identificadores autorizados: **idêntica**, demonstrando preservação de SQL, parâmetros, retornos, assinaturas e controle de fluxo. Mapeamento e resultado em `artifacts/repository-names-validation.json`. Compilação Python, busca de referências e diff sem erros.

Suíte integral existente: **90 aprovados, zero falhas/erros/pulos em 263,10s**. JUnit em `artifacts/repository-names-acceptance.xml`. Inclui contratos OpenAPI, isolamento/reabertura de SQLite, regras financeiras, auditoria, todas as jornadas e testes de navegador. Dois avisos de depreciação das dependências, sem falhas. Nenhuma alteração de teste ou recurso visual foi necessária para esta renomeação.

[Convenção de nomes e estrutura](../app/README.md). Constituição preservada; sem DDL, novas dependências, commit ou push. Validação local; Colab/Drive reais não foram reexecutados.
