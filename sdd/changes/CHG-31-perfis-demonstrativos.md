# CHG-31 — Devedor, boa pagadora e poupador

**Aprovado explicitamente pelo usuário antes do código, incluindo o reset da demo no Colab com Drive desligado.** A apresentação ocorre no Google Colab. O ambiente local serve aos testes.

## Objetivo e escopo

Reaproveitar os três clientes fictícios do CHG-30 para demonstrar a diferença entre dívida em atraso, dívida quitada e poupança sem empréstimo. Os nomes identificam cenários iniciais da demonstração. A aplicação continua sem classificação automática de risco e sem contratação ou pagamento de empréstimo pela interface.

| ID e nome de demonstração | Contas e saldos iniciais | Empréstimos e parcelas |
| --- | --- | --- |
| 1 · Carlos Devedor | Corrente 1 com R$ 1.000,00 e poupança 2 com R$ 500,00 | Contrato 1 de R$ 300,00 em atraso. Uma parcela vencida e não paga de R$ 100,00 e duas futuras de R$ 100,00. |
| 2 · Mariana Boa Pagadora | Corrente 3 com R$ 2.000,00 | Contrato 2 de R$ 300,00 quitado. Três parcelas de R$ 100,00 pagas em dia. |
| 3 · Pedro Poupador | Poupança 4 com R$ 50.000,00 | Nenhum contrato ou parcela, inclusive no histórico. |

Os saldos de Carlos e Mariana e os valores dos contratos preservam a referência do CHG-30. O saldo de Pedro foi definido para representar uma reserva alta. Carlos continua sendo a seleção inicial. Todos os cadastros ficam ativos.

## Requisitos

- **RF-89** · Mostrar os três perfis em Trocar, na entrada e na Home, mantendo IDs de clientes, cartões e chaves Pix existentes. A troca deve isolar saldos, contratos e parcelas do titular.
- **RF-90** · Mostrar a situação do contrato em Empréstimos, o vencimento e a situação de cada parcela e, quando houver pagamento, data e valor pago. Para Pedro, apresentar o estado vazio. Usar os dados retornados pela API.
- **RNF-39** · Conciliar saldos com o extrato em centavos, inclusive os créditos dos contratos e os pagamentos de Mariana. Datas históricas devem respeitar a ordem de contratação, vencimento e pagamento. Calcular vencimentos em relação à data da criação ou do reset.

## Banco, contratos e atualização

Preservar as dez tabelas, os 83 atributos, a versão BASICO_1 e as 17 rotas. Os nomes fictícios vêm de `nome_completo`. O campo `status_emprestimo` retorna `INADIMPLENTE` ou `QUITADO`. As parcelas usam `ATRASADA`, `PENDENTE` ou `PAGA`, com `pago_em` e `valor_pago` compatíveis. A consulta de empréstimos de Pedro retorna HTTP 200 com `dados.itens` vazio. A entrada continua consultando apenas cadastro e contas por HTTP.

Criar os cenários na inicialização de banco novo e em **Resetar Demo**. Preservar bancos existentes na abertura. Para ativar os novos dados na sessão atual do Colab após a publicação, usar o reset confirmado da demo com Drive desligado. Ele substitui os lançamentos fictícios dessa sessão. Não apagar backups nem bancos locais existentes. Ao resetar, recarregar o seletor para evitar nomes antigos. A possibilidade de um cliente sem conta continua prevista e testada em base temporária.

## Critérios de aceite

1. **CA89-01** · Dada uma base nova, quando abrir Trocar, então aparecem exatamente Carlos Devedor, Mariana Boa Pagadora e Pedro Poupador. Ao entrar em cada perfil, a Home mostra a conta correta e o fluxo mostra Entrada, Clientes e Contas.
2. **CA90-01** · Dado Carlos, quando consultar o contrato e suas parcelas, então o contrato está em atraso, a primeira parcela venceu antes da data de referência e não foi paga e as demais estão pendentes com vencimentos futuros.
3. **CA90-02** · Dada Mariana, quando consultar o contrato, então ele consta como quitado e cada parcela tem pagamento integral até o vencimento. Os três débitos somam o crédito liberado e o saldo inicial é R$ 2.000,00.
4. **CA90-03** · Dado Pedro, quando entrar e abrir Empréstimos, então a poupança mostra R$ 50.000,00 e a lista está vazia. Um pedido de parcelas de outro titular retorna 403.
5. **CA90-04** · Dada uma movimentação, quando reabrir o banco, então ela permanece. Quando confirmar o reset, então os três cenários voltam ao estado inicial, com extratos conciliados, chaves estrangeiras válidas e sem duplicação. A troca de perfil não reaproveita dados do anterior.

## Tarefas

- [x] T-275 · Inspecionar a base e sincronizar a proposta SDD.
- [x] T-276 · Obter aprovação explícita do incremento e do reset da sessão de demonstração.
- [x] T-277 · Preparar dados, extratos, estados dos contratos e telas de consulta.
- [x] T-278 · Executar os cinco cenários e as regressões de API, navegador, cliente sem conta e notebook.
- [x] T-279 · Publicar em main, validar os três perfis no Colab e sincronizar as páginas afetadas do Confluence com as evidências.

[Relatório de validação do CHG-31](../../validation/chg31.md).
