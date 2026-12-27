# Pix: saldo, cartão e empréstimo

Implementação local dos CHGs 22 e 23, aprovados antes do código. O simulador continua em um FastAPI, uma porta e um SQLite. Todos os dados e pagamentos são fictícios.

## Testar pela interface

1. Trocar → Mariana → Entrar → Continuar no aviso inicial. Autorize crédito no Pix; para mostrar também empréstimo, autorize a modalidade Crédito pessoal. Ver depois mantém acesso à Home/Pix com saldo sem autorizar ofertas.
2. Pix → manter o CNPJ sintético preenchido → informar R$1.000 → Continuar → confirmar o destinatário.
3. Se faltarem fontes, clicar em **Autorizar consulta para avaliação**. Após aceitar, a mesma consulta volta às formas de pagamento. Recusar conserva saldo; consulta vencida exige nova identificação/confirmacão.
4. Escolher **Cartão de crédito — à vista ou parcelado**, selecionar prazo, simular, conferir custos/capacidade/limite e aceitar as condições. Após confirmar, abrir **Visualizar parcelas do cartão**.
5. Em outra consulta, escolher **Empréstimo para pagar o Pix**. Simular/contratar cria contrato de Crédito pessoal e parcelas de empréstimo, sem consumir limite do cartão.

O valor inicial R$50 permite cartão se elegível; empréstimo exige pelo menos R$100 na política vigente. Ausência de opção traz causa própria: opt-in, modalidade, carência, fontes, limite, risco ou indisponibilidade técnica. Bom Pagador não equivale a aprovação automática.

## Instrumentos e consentimento

| Forma | Fonte | Efeito | Autorização adicional |
| --- | --- | --- | --- |
| SALDO | Saldo da conta | Débito do saldo e um Pix | Confirmação do destinatário |
| CARTAO | Limite disponível | Operação e parcelas próprias do cartão; saldo preservado | Opt-in Pix eficaz, fontes e avaliação de cartão |
| CREDITO | Empréstimo pessoal | Contrato e parcelas de Crédito pessoal; valor integral ao recebedor | Modalidade Crédito pessoal + opt-in Pix eficaz, fontes e avaliação de empréstimo |

Os sete checkboxes de modalidades permanecem. Cartão não vira uma oitava modalidade nem depende do checkbox Crédito pessoal. Nenhuma categoria ilustrativa Cartões foi recolocada no menu. Operações de cartão estão no comprovante e em **Empréstimos → Todas as opções → Minhas operações e parcelas**; o Painel também permite abrir suas parcelas.

Cartões fictícios têm limites iniciais de R$1.000/R$6.000/R$10.000 para ACC-01/02/03, sem consumo inicial. Carlos continua bloqueado por risco. A política CARTAO-PIX-DEMO-1 usa 1x a 0% e 2…12x a 2% a.m. pelo método Price. Arredondamento em centavos e ajuste final conservam a soma exata; o limite compromete **total financiado**, incluindo juros demonstrativos. Não há IOF/seguros/tarifas ou CET completo. Parcelas pertencem a faturas futuras configuradas por fechamento/vencimento, sem ações fictícias de pagar fatura.

## APIs e recuperação

Simulação: `POST /api/v1/cartoes/pix/simular`, com `conta_id`, `consulta_id`, `valor_brl` e `prazo_meses`. HTTP200 contém `aprovada`, `resultado`, custos, cronograma, limite, antes/depois e expiração; NEGADO não permite efetivar.

Confirmação: `POST /api/v1/pix/confirmar`, com `Idempotency-Key` e forma CARTAO, `simulacao_cartao_id`, conta/consulta e `aceito_condicoes=true`. SALDO rejeita simulações; CREDITO usa somente o campo legado `simulacao_id`.

HTTP201 confirma Pix e instrumento. HTTP202 significa **pendente**, com botão **Verificar conclusão**, que chama `POST /api/v1/pix/{consulta_id}/reconciliar`. Não enviar outro Pix. O comando e as reservas ficam no SQLite; o navegador guarda somente o identificador pendente por conta/sessão para restaurar o botão ao recarregar.

Pix reserva capacidade no Motor e limite em Cartões, solicita o pagamento a Operações e só depois confirma operação/parcelas e vínculo canônico. Timeout após possível pagamento mantém reservas. Recuperação consulta o resultado autoritativo; pagamento comprovado conclui uma vez, ausência definitiva permite compensação. Nunca liberar apenas porque passou o relógio. Mesmo pedido/chave mantém identidade; payload/contexto divergentes retornam409. Autorização recusada403, efetivação inapta422, dependência indisponível503; falha técnica não vira reprovação financeira.

Consultar `/docs` ou clicar no endpoint do Raio-X para contratos e regras. As 17 rotas novas totalizam60 caminhos OpenAPI3.0.3. Rotas internas exigem tickets/comprovantes efêmeros e callers autorizados; IDs livres enviados pelo navegador não autorizam reservas.

## Dados e atualização

Cartões possui seis tabelas próprias; Motor possui `motor_reservas_capacidade`; Pix possui `pix_financiamentos_fluxos`. Operações permanece proprietário de `pix_transacoes`, contas e contratos de empréstimo. Migrações administrativas versionadas preservam evidências/IDs/valores/checksums históricos, com backup SQLite e rollback em falha. Não apagar o banco para atualizar.

Painel obtém exposições do cartão por HTTP e as agrega a CORE_BANESTES. Permanecem três fontes Bronze, deduplicação Silver e métricas Gold únicas. Cada cartão financiado tem identidade `CARTAO_PIX:<operacao_id>`; limite não é dívida, e reservas ainda fora do Gold são consideradas separadamente pelo Motor. Confirmações de empréstimo e cartão reservam capacidade atomicamente e revalidam fontes; compromissos observados não contam duas vezes.

O Fluxo mostra essas chamadas HTTP reais, com pais/IDs/status e cadência visual existente. **Ferramentas → Fluxogramas por cenário → Pix com cartão ou empréstimo** contém os dois caminhos e recuperação, exportáveis em A3 paisagem. A exportação é educativa e não executa pagamentos.

Para carregar localmente, reinicie o servidor uma vez e use Ctrl+F5. O notebook permanece com recursos inline/no-store, URLs relativas e uma porta. Estas alterações só chegam ao clone do Colab após publicação; nenhuma publicação integra esta rodada.
