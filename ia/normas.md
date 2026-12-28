# Resoluções BCB 601, 602 e 603

Resumo do que as três normas pedem e de como isso aparece no simulador. Todas são de 23/10/2026. Em dúvida, vale o texto oficial.

| Norma | Tema | Vale a partir de |
| --- | --- | --- |
| **602** | Autorização do cliente para receber ofertas | 31/03/2027 |
| **601** | Painel de Dívidas, simulação obrigatória e alertas | 01/07/2027 |
| **603** | Oferta de crédito durante o Pix | 01/07/2027 |

A 601 e a 602 valem para pessoa física, inclusive empresário individual (601, art. 1º; 602, art. 2º). O relógio do simulador começa em 01/07/2027, com as três em vigor.

## 601: Painel de Dívidas

| Artigo | O que pede | No simulador |
| --- | --- | --- |
| 2º, §§ 1º e 2º | Capacidade de pagamento com critério conservador; método definido pela instituição | Parcelas do mês divididas pela renda mensal |
| 3º | Painel com dívidas, detalhes, comprometimento, simulação e alertas | `GET /api/v1/capacidades/painel-dividas/{id}` |
| 3º, § 1º | Contínuo nos canais eletrônicos; na hora, em papel, no presencial; em até 1 dia útil nos demais | Só o app é simulado |
| 3º, § 2º | Dívidas próprias, com a posição do último dia do mês anterior. SCR e Open Finance passam a ser exigidos 365 dias depois do prazo de adequação do art. 11 | As duas fontes já são demonstradas |
| 3º, §§ 3º a 5º | Dado compartilhado pelo cliente aparece; SCR e Open Finance pedem consentimento específico | Sem autorização, a fonte fica de fora e o painel é parcial |
| 4º | Cartão, cheque especial, operações de crédito e outros créditos, com filtro por modalidade e instituição, vincendos e vencidos e gráficos | Cartão e cheque especial do próprio banco ainda faltam |
| 4º, § 3º | Caminho rápido até o contrato, o DDC, a amortização e a liquidação antecipada | Ainda falta |
| 5º | Simulação obrigatória antes de contratar | O banco de dados recusa contrato sem simulação |
| 6º | Mostrar parcela, peso da parcela, comprometimento total, renda que sobra e evolução futura | `POST .../painel-dividas/{id}/simular` |
| 6º, parágrafo único | Ciência formal do cliente antes de concluir | Campo `ciente_condicoes`; a data fica em `ciencia_em` |
| 7º | Alertar quando: I, fora do perfil; II, não cabe na renda; III, sinais de endividamento desproporcional; IV, chega a **40%** | Alerta, nunca bloqueio |
| 8º | Guardar registros por 5 anos | `retencao_ate` |

## 602: autorização para ofertas

**Oferta ativa** é toda comunicação comercial que o banco inicia para um cliente determinado, por qualquer canal, inclusive por terceiros (art. 3º, parágrafo único). Aplicativo, e-mail, SMS, push e correspondente seguem a mesma regra.

| Artigo | O que pede |
| --- | --- |
| 4º | O cliente escolhe os produtos de que aceita receber oferta |
| 4º, § 1º | Sem escolha registrada, o banco pode ofertar todos |
| 4º, § 2º | A opção aparece com destaque em cada canal usado para ofertar |
| 4º, § 4º | Produto que o cliente busca sozinho, em ambiente próprio, continua disponível |
| 5º | Oferta de crédito e de cartão com linguagem clara, sem estimular uso exagerado |
| 5º, § 1º, I | **Vulnerável:** só com autorização prévia, específica e individual por modalidade, nunca em lote |
| 5º, § 1º, II | **Vulnerável:** só renegociação, portabilidade ou migração mais vantajosa, sem dinheiro novo |
| 5º, § 2º | Essa autorização é renovada pelo menos uma vez por ano |
| 5º, § 3º | Proibido trazer outros produtos já marcados na contratação |
| 7º | Revogação a qualquer hora, com efeito imediato, e alerta semestral sobre esse direito |
| 8º | Toda oferta depende antes de avaliação do perfil e da capacidade de pagamento, mesmo com autorização |
| 9º | Guardar registros por 5 anos |

### Quem é vulnerável (art. 6º)

A norma fala em "circunstâncias que demandam atenção qualificada". O projeto chama de **cliente vulnerável**. Basta **um** destes critérios:

| Critério | Código | Regra |
| --- | --- | --- |
| I. Renda insuficiente | `MINIMO_EXISTENCIAL` | Renda menos despesas essenciais menos parcelas, abaixo do mínimo. Valor provisório: R$ 600,00 |
| II. Fragilidade ou pouco conhecimento | `IDADE_ESCOLARIDADE` | A norma cita idade e escolaridade, sem número. Valor provisório: 60 anos. A faixa de escolaridade ainda precisa de aval |
| III. Rotativo persistente | `ROTATIVO_PERSISTENTE` | 3 ou mais faturas no rotativo ou parceladas em 6 meses |
| IV. Atraso persistente | `ATRASO_PERSISTENTE` | Saldo vencido há 90 dias ou mais, em qualquer instituição |

Escolaridade `NAO_INFORMADA` é falta de dado, não prova de fragilidade.

## 603: crédito durante o Pix

| Artigo | O que pede |
| --- | --- |
| 7º-A, parágrafo único | O cheque especial da própria conta fica fora destas regras |
| 15-D, § 1º | Quem recebe o Pix recebe tudo na hora, mesmo que o pagador parcele |
| 15-D, §§ 2º e 3º | O crédito é contratado junto com o Pix, depende da liquidação e cobre parte ou todo o valor |
| 15-D, § 6º | Se a parcela vem na fatura, esse saldo não pode entrar no rotativo |
| 15-F | Autorização prévia, que só vale **24 horas** depois. A retirada vale na hora |
| 15-G | Oferecer o crédito é opcional para o banco |
| 15-J | Proibido em valor maior que o Pix, em Pix agendado e em Pix para saque ou troco |
| 15-N | O app precisa de uma área de consulta desses contratos e de um simulador |
| 41-A, §§ 4º e 5º | Valor devolvido, inclusive pelo MED, abate a dívida **inteiro** e sem o cliente pedir |

No projeto, se a devolução passar do saldo devedor, a sobra vai para a conta do cliente. O desconto de juros na antecipação ainda precisa ser definido.

## Como as três se encontram

O Pix no crédito passa pelas três: autorização e 24 horas (603), simulação e ciência (601) e as regras de oferta (602).

A decisão sobre uma oferta segue esta ordem. A primeira resposta que barrar define o motivo:

1. O cliente procurou o crédito? Nunca suprimir; no máximo alertar.
2. É vulnerável? Só passa com autorização válida, em condição melhor e sem dinheiro novo.
3. Recusou ou revogou a modalidade? Suprimir.
4. É crédito no Pix? Suprimir sem autorização ou antes de 24 horas.
5. Está fora do perfil ou não cabe na renda? Suprimir.
6. Chega a 40% da renda ou há dívida vencida? Alertar, sem bloquear.

A ordem é uma proposta do projeto, montada a partir dos artigos. O canal fica registrado, mas nunca muda o resultado.

## Em aberto

Estes pontos dependem de aval de uma área do banco. Trate como hipótese, não como regra:

- mínimo de R$ 600,00, idade de 60 anos e faixa de escolaridade;
- prazo de 24 horas para contratar depois de simular;
- FGTS e antecipação fora do comprometimento mensal;
- taxas de todas as modalidades, que são fictícias;
- se renegociação precisa de autorização separada. O cliente de teste 107 supõe que sim;
- se o vulnerável autorizado pode ver crédito no Pix. Hoje o projeto supõe que não.

## Vocabulário

| Termo | Significado |
| --- | --- |
| Suitability | O produto combina com o perfil do cliente |
| Affordability | O cliente consegue pagar |
| Mínimo existencial | Renda que precisa sobrar para o básico |
| Dinheiro novo | Valor extra liberado, além da dívida que já existe |
| Rotativo | Parte da fatura que ficou financiada |
| SCR | Sistema do Banco Central com as dívidas do cliente em todos os bancos |
| Open Finance | Dados que o cliente autoriza um banco a compartilhar com outro |
| DDC | Documento Descritivo do Crédito, com os dados da dívida |
| MED | Mecanismo Especial de Devolução do Pix, usado em fraude ou falha |
| Suprimir | Não mostrar a oferta |
