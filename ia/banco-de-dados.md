# Banco de dados

SQLite com 32 tabelas em 10 grupos. Quase todas partem de `clientes`. Aqui está o que cada tabela guarda e o que vem em cada coluna. Todos os dados são fictícios.

A estrutura oficial está em [app/schema.sql](../app/schema.sql). Se os dois divergirem, vale o código. As quantidades de linhas são do banco recém-criado, com os clientes de teste ligados.

## Onde fica e como consultar

| Onde o app roda | Arquivo |
| --- | --- |
| Colab (`squads.ipynb`) | `/content/banco-<branch>.db`, um por branch |
| Computador | `runtime/simulador.db` |
| Testes | Arquivo temporário, criado e descartado a cada execução |

O arquivo `.db` não vai para o Git. Ele é criado sozinho quando o app liga. Para só olhar os dados, abra em modo de leitura:

```python
import sqlite3
banco = sqlite3.connect('file:runtime/simulador.db?mode=ro', uri=True)
banco.execute('SELECT id_cliente, nome_completo FROM clientes').fetchall()
```

**Para mudar a estrutura:** a tabela é alterada em `app/schema.sql` e a atualização dos bancos antigos em `app/database.py` (`migrate`). As duas são do Tech Lead, porque a mudança vale para todos os squads.

**Travas do próprio banco:** contrato aprovado sem `id_simulacao` e `ciencia_em` é recusado, assim como contrato de modalidade inexistente. Não tente contornar: use `registrar_contrato`.

## Ligações entre tabelas

A maioria das tabelas tem `id_cliente`, que liga com `clientes`. As outras ligações:

| De | Para |
| --- | --- |
| `clientes.id_endereco`, `agencias.id_endereco` | `enderecos` |
| `contas.id_agencia`, `contas.id_tipo_conta` | `agencias`, `tipos_contas` |
| `chaves_pix.id_conta`, `transacoes.id_conta`, `emprestimos.id_conta_destino` | `contas` |
| `faturas_cartao.id_cartao` | `cartoes_credito` |
| `parcelas_emprestimo.id_emprestimo`, `devolucoes_pix.id_emprestimo` | `emprestimos` |
| `emprestimos.id_contrato_origem`, `ofertas.id_contrato_origem` | `emprestimos`, o contrato antigo |
| `emprestimos.id_simulacao` | `evidencias_painel_dividas.evidencia_id` |
| `emprestimos.codigo_modalidade` | `modalidades_emprestimo.codigo`, garantida por trava |
| `decisoes_oferta.id_oferta`, `decisoes_oferta.id_avaliacao` | `ofertas`, `avaliacoes_cliente` |

## Os grupos

| Grupo | Tabelas | Para que serve |
| --- | --- | --- |
| Cadastro | 5 | Quem é o cliente e quanto ganha |
| Conta | 6 | Saldo, extrato, Pix, FGTS e restituição |
| Crédito | 5 | Contratos, parcelas e cartões no próprio banco |
| Dívidas por fonte | 3 | O que o cliente deve em outros bancos e o histórico mensal |
| Squad 1: Consentimento | 3 | O que o cliente autorizou, recusou ou revogou |
| Squad 2: Perfil | 1 | Se o cliente é vulnerável e o que combina com ele |
| Squad 3: Painel | 4 | As dívidas reunidas e a prova de cada consulta |
| Squad 4: Ofertas | 2 | Cada oferta e o motivo de liberar ou bloquear |
| Squad 5: Contratos e Pix | 1 | Pix devolvido e o abatimento na dívida |
| Regras e relógio | 2 | Limites das normas e data simulada |

## Colunas que se repetem

Estas colunas têm o mesmo sentido em todas as tabelas. Por isso, não aparecem de novo nas listas abaixo.

| Coluna | O que contém |
| --- | --- |
| `id_` + nome da tabela | Número único da linha (ex.: `id_conta`, `id_oferta`) |
| `id_cliente` | De quem é o registro; liga com `clientes` |
| `criado_em`, `criada_em`, `atualizado_em` | Quando a linha foi criada ou atualizada |
| `ocorrido_em` | Data do fato, no relógio simulado |
| `registrado_em` | Hora real em que a linha foi gravada |
| `evidencia_id` | Código único da prova, para citar o registro |
| `correlation_id` | Código que junta tudo o que veio da mesma chamada |
| `retencao_ate` | Até quando guardar: 5 anos depois do fato |
| `hash_sha256` | Impressão digital do registro: se o conteúdo mudar, ela deixa de bater |

**Como ler os valores:**

- **Dinheiro:** em centavos. `400000` é R$ 4.000,00.
- **Taxa de juros ao mês:** `390` é 3,90%.
- **Coluna terminada em `_bps`:** percentual. `4000` é 40%.
- **Sim ou não:** `1` é sim, `0` é não.
- **Coluna terminada em `_json`:** guarda uma lista ou um conjunto de campos em texto.
- **🔒 ao lado do nome da tabela:** só aceita linha nova. O banco recusa editar ou apagar.

## Cadastro

### clientes

Uma linha por pessoa. Começa com 15: 3 de demonstração (1 a 3) e 12 de teste (101 a 112).

| Coluna | O que contém |
| --- | --- |
| `id_endereco` | Endereço do cliente; liga com `enderecos` |
| `nome_completo` | Nome; nos clientes de teste, já diz a situação (ex.: “Teste 05 · Atraso de 90 dias”) |
| `cpf`, `email`, `telefone` | Dados de contato fictícios; o telefone pode ficar vazio |
| `data_nascimento` | Usada para calcular a idade (602, art. 6º, II) |
| `escolaridade` | `NAO_INFORMADA`, `SEM_ESCOLARIDADE`, `FUNDAMENTAL`, `MEDIO` ou `SUPERIOR` |
| `status_cadastro` | `ATIVO`, `BLOQUEADO` ou `INATIVO` |

### dados_profissionais

Trabalho e renda, uma linha por cliente. Começa com 15.

| Coluna | O que contém |
| --- | --- |
| `tipo_vinculo` | `CLT_PRIVADO`, `CLT_PUBLICO`, `SERVIDOR_ESTATUTARIO`, `APOSENTADO_INSS`, `AUTONOMO` ou `EMPRESARIO_INDIVIDUAL` |
| `empresa_orgao`, `cargo_ocupacao` | Onde trabalha e em que função |
| `salario_mensal` | Renda por mês; base do comprometimento de renda |
| `despesas_essenciais` | Gastos básicos do mês; base do mínimo existencial |
| `banco_recebimento_salario` | Banco em que recebe o salário |
| `data_admissao` | Data de entrada no emprego |

### enderecos

Endereço usado por clientes e agência. Começa com 1, compartilhado por todos.

| Coluna | O que contém |
| --- | --- |
| `logradouro`, `numero`, `complemento`, `bairro` | Rua e complemento |
| `cidade`, `uf`, `cep` | Cidade, estado com 2 letras e CEP com 8 números |

### agencias

Agência das contas. Começa com 1, a “Agência demonstrativa”.

| Coluna | O que contém |
| --- | --- |
| `id_endereco` | Endereço da agência; liga com `enderecos` |
| `numero_agencia`, `nome_agencia` | Identificação da agência |
| `status_agencia` | `ATIVA` ou `INATIVA` |

### tipos_contas

Lista dos tipos de conta. Começa com 2: corrente e poupança.

| Coluna | O que contém |
| --- | --- |
| `codigo`, `descricao` | `CORRENTE` ou `POUPANCA`, e o nome para exibir |
| `permite_cheque_especial` | Se o tipo aceita cheque especial; hoje os dois estão como não |
| `permite_rendimento` | Se o tipo rende; só a poupança |

## Conta

### contas

Contas dos clientes. Começa com 16.

| Coluna | O que contém |
| --- | --- |
| `id_agencia`, `id_tipo_conta` | Agência e tipo; ligam com `agencias` e `tipos_contas` |
| `numero_conta` | Número da conta (ex.: `900001-0`) |
| `saldo_atual` | Saldo; nunca fica negativo |
| `limite_cheque_especial` | Limite contratado |
| `cheque_especial_usado` | Quanto do limite está em uso; não passa do limite |
| `status_conta` | `ATIVA`, `ENCERRADA` ou `BLOQUEADA` |
| `aberta_em` | Data de abertura |

### chaves_pix

Chaves Pix de cada conta. Começa com 15.

| Coluna | O que contém |
| --- | --- |
| `id_conta` | Conta que recebe; liga com `contas` |
| `tipo_chave` | `CPF`, `EMAIL`, `TELEFONE` ou `ALEATORIA` |
| `valor_chave` | A chave em si (ex.: `teste105@example.invalid`) |
| `ativa` | Se ainda está valendo |

### transacoes

É o extrato: cada entrada ou saída da conta. Começa com 22.

| Coluna | O que contém |
| --- | --- |
| `id_conta` | Conta movimentada; liga com `contas` |
| `tipo_operacao` | `PIX_ENVIADO`, `PIX_RECEBIDO`, `DEPOSITO`, `SAQUE`, `EMPRESTIMO_CREDITO` ou `PAGAMENTO_PARCELA` |
| `natureza` | `CREDITO` (entrou) ou `DEBITO` (saiu) |
| `valor`, `saldo_apos_operacao` | Valor do movimento e saldo depois dele |
| `codigo_e2e_pix` | Código do Pix; é o mesmo em quem envia e em quem recebe |
| `chave_pix_contraparte` | Chave Pix da outra ponta |
| `descricao` | Texto que aparece no extrato |
| `status_transacao` | `PENDENTE`, `CONCLUIDA`, `ESTORNADA` ou `FALHOU` |
| `ocorrida_em` | Data do movimento |

### saldos_fgts

FGTS do cliente, no máximo uma linha por pessoa. Começa com 2: clientes 1 e 2.

| Coluna | O que contém |
| --- | --- |
| `saldo_total` | Saldo do FGTS |
| `saldo_disponivel` | Parte ainda livre para antecipar; nunca passa do total |
| `saque_aniversario_ativo` | Se aderiu ao saque-aniversário |

### bloqueios_fgts

Parte do FGTS travada como garantia de um empréstimo. Começa vazia.

| Coluna | O que contém |
| --- | --- |
| `referencia` | Código do pedido; evita bloquear duas vezes o mesmo |
| `codigo_trava_caixa` | Código do bloqueio, simulando a Caixa (ex.: `TRV-FGTS-…`) |
| `valor_bloqueado` | Valor travado |

### restituicoes_ir

Restituição do Imposto de Renda, no máximo uma por cliente. Começa com 3: clientes 1 a 3.

| Coluna | O que contém |
| --- | --- |
| `ano_exercicio` | Ano da declaração |
| `valor_restituicao` | Quanto tem a receber |
| `banco_destino_restituicao` | Banco indicado para receber |
| `status_lote` | `A_RECEBER`, `PAGA` ou `MALHA_FINA` |
| `previsao_credito` | Data prevista do pagamento |

## Crédito

### modalidades_emprestimo

Lista das modalidades de crédito. Começa com 9; Renegociação e Crédito no Pix estão desligadas (`ativa` = 0).

| Coluna | O que contém |
| --- | --- |
| `codigo` | Código usado no resto do banco (ex.: `CREDITO_PESSOAL`, `SAQUE_FGTS`) |
| `nome`, `descricao` | Nome e explicação para exibir |
| `ordem_exibicao` | Posição na tela |
| `ativa` | Se a modalidade aparece para contratar |

### emprestimos

Contratos de crédito feitos no banco. Começa com 7. Um contrato aprovado só entra com simulação e ciência do cliente (601, arts. 5º e 6º).

| Coluna | O que contém |
| --- | --- |
| `id_conta_destino` | Conta que recebe o dinheiro; pode ficar vazia |
| `codigo_modalidade` | Modalidade; liga com `modalidades_emprestimo` |
| `valor_solicitado`, `valor_liberado` | Quanto pediu e quanto foi liberado |
| `taxa_juros_mensal` | Juros ao mês |
| `quantidade_parcelas`, `valor_parcela` | Prazo e valor de cada parcela |
| `periodicidade` | `MENSAL`, `ANUAL` ou `UNICA` |
| `fonte_pagamento` | De onde sai o pagamento: `RENDA`, `FGTS` ou `RECEBIVEL` |
| `status_emprestimo` | `SOLICITADO`, `APROVADO`, `QUITADO` ou `INADIMPLENTE` |
| `contratado_em` | Data do contrato |
| `id_simulacao` | Simulação que deu origem; liga com `evidencias_painel_dividas` |
| `ciencia_em` | Quando o cliente confirmou que viu os resultados |
| `id_contrato_origem` | Contrato antigo, em caso de renegociação |
| `codigo_e2e_pix` | Código do Pix, quando é Pix pago com crédito |

### parcelas_emprestimo

Cada parcela de cada contrato. Começa com 55. O atraso é calculado pelo vencimento, não por um número fixo.

| Coluna | O que contém |
| --- | --- |
| `id_emprestimo` | Contrato; liga com `emprestimos` |
| `numero_parcela`, `data_vencimento` | Qual parcela é e quando vence |
| `valor_principal`, `valor_juros`, `valor_total` | Composição da parcela; o total é a soma dos dois |
| `valor_pago`, `pago_em` | Quanto e quando foi pago |
| `status_parcela` | `PENDENTE`, `PAGA` ou `ATRASADA` |

### cartoes_credito

Cartões dos clientes. Começa com 7.

| Coluna | O que contém |
| --- | --- |
| `ultimos_digitos`, `bandeira` | 4 últimos números e `VISA`, `MASTERCARD` ou `ELO` |
| `limite_total`, `limite_disponivel` | Limite do cartão e quanto ainda está livre |
| `status_cartao` | `ATIVO`, `BLOQUEADO` ou `CANCELADO` |
| `emitido_em` | Data de emissão |

### faturas_cartao

Uma fatura por mês e por cartão. Começa com 24: seis meses dos clientes 106, 107, 111 e 112. Serve para o critério do rotativo (602, art. 6º, III).

| Coluna | O que contém |
| --- | --- |
| `id_cartao` | Cartão; liga com `cartoes_credito` |
| `competencia` | Mês da fatura (ex.: `2027-06`) |
| `data_vencimento` | Dia do vencimento |
| `valor_total`, `valor_pago` | Valor da fatura e quanto foi pago |
| `situacao` | `ABERTA`, `PAGA`, `ROTATIVO`, `PARCELADA` ou `ATRASADA`; contam para o critério `ROTATIVO` e `PARCELADA` |

## Dívidas por fonte

### carteira_scr

Dívidas em outros bancos, como o SCR do Banco Central informaria. Começa com 7.

| Coluna | O que contém |
| --- | --- |
| `chave_contrato_canonica` | Código do contrato; é igual nas duas fontes e serve para achar repetição |
| `instituicao` | Banco credor |
| `tipo_obrigacao` | `OPERACAO_CREDITO`, `CARTAO_POS_PAGO`, `CHEQUE_ESPECIAL` ou `OUTROS_CREDITOS` |
| `codigo_modalidade` | Tipo de crédito |
| `saldo_devedor_nominal` | Total que falta pagar |
| `valor_vincendo`, `valor_vencido` | Parte que ainda vai vencer e parte já vencida |
| `dias_atraso`, `vencido_desde` | Dias de atraso e data em que começou |
| `parcela_mensal`, `parcelas_vincendas` | Valor por mês e quantas parcelas faltam |
| `data_base` | Data da informação: último dia do mês anterior |
| `ativo` | Se a dívida ainda existe |

### obrigacoes_open_finance

Dívidas em outros bancos, como o Open Finance informaria. Começa com 5. As colunas são as mesmas de `carteira_scr`, com duas diferenças:

| Coluna | O que contém |
| --- | --- |
| `data_posicao` | Data da informação; substitui `data_base` |
| `dias_atraso` | Não existe aqui: o atraso é calculado a partir de `vencido_desde` |

### posicoes_divida 🔒

Como cada dívida estava no fim de cada mês, de fevereiro a junho de 2027. Começa com 70 e alimenta o gráfico de evolução do painel.

| Coluna | O que contém |
| --- | --- |
| `chave_contrato_canonica` | Código do contrato |
| `fonte` | `CORE_BANESTES` (o próprio banco), `OPEN_FINANCE` ou `SCR_BACEN` |
| `data_base` | Último dia do mês |
| `saldo_devedor_nominal`, `valor_vencido`, `parcela_mensal` | Situação da dívida naquele dia |

## Squad 1: Consentimento

### consentimentos_ofertas 🔒

Cada escolha do cliente sobre receber ofertas. Começa com 5. Vale sempre a linha mais recente de cada cliente e modalidade.

| Coluna | O que contém |
| --- | --- |
| `tipo_oferta` | Uma entre 12 opções, como `CREDITO_PESSOAL`, `CARTAO_CREDITO`, `CHEQUE_ESPECIAL`, `RENEGOCIACAO` e `CREDITO_NO_PIX` |
| `norma_referencia` | `BCB_602` (ofertas) ou `BCB_603` (crédito no Pix) |
| `acao` | `AUTORIZADA`, `RECUSADA` ou `REVOGADA` |
| `carencia_ate` | Fim da espera de 24 horas; só no crédito no Pix |
| `valida_ate` | Fim da validade; usado na autorização anual do cliente vulnerável |
| `versao_termo`, `finalidade` | Texto que o cliente aceitou e para quê |
| `canal`, `metodo_autenticacao` | Por onde respondeu e como se identificou |
| `ip_origem`, `user_agent` | De qual endereço e aparelho veio a resposta |

### autorizacoes_servicos_externos 🔒

Permissão para consultar dados do cliente fora do banco. Começa com 2: clientes 104 e 105 liberaram o SCR.

| Coluna | O que contém |
| --- | --- |
| `servico_externo` | `CAIXA_FGTS`, `RECEITA_IRPF`, `OPEN_FINANCE` ou `SCR` |
| `acao` | `CONCEDIDA` ou `REVOGADA` |
| `versao_termo`, `finalidade`, `canal`, `metodo_autenticacao`, `ip_origem`, `user_agent` | Mesmo sentido de `consentimentos_ofertas` |

### avisos_cliente

Avisos que o banco precisa mandar ao cliente. Começa vazia: ainda falta o código que grava.

| Coluna | O que contém |
| --- | --- |
| `tipo` | `REVOGACAO_SEMESTRAL`, `RENOVACAO_ANUAL`, `VENCIMENTO_PIX` ou `DEVOLUCAO_PIX` |
| `canal` | Por onde o aviso foi enviado |
| `mensagem` | Texto enviado |

## Squad 2: Perfil

### avaliacoes_cliente 🔒

Resultado de cada avaliação do cliente. Começa vazia: ainda falta o código que grava.

| Coluna | O que contém |
| --- | --- |
| `vulneravel` | `1` se algum dos quatro critérios da 602, art. 6º, foi atendido |
| `criterios_json` | Os quatro critérios e qual deles indicou vulnerabilidade |
| `adequacao_json` | Para cada modalidade, se combina com o perfil do cliente |
| `comprometimento_renda_bps` | Parte da renda já comprometida na hora da avaliação |
| `versao_regra` | Versão da regra usada, para explicar o resultado depois |

## Squad 3: Painel

A cada cálculo do painel, os dados passam pelas quatro tabelas abaixo, nesta ordem. Todas ganham linhas quando alguém abre o painel ou simula.

### datalake_bronze_raw

A resposta de cada fonte, do jeito que chegou. Começa vazia.

| Coluna | O que contém |
| --- | --- |
| `fonte` | `CORE_BANESTES`, `OPEN_FINANCE` ou `SCR_BACEN` |
| `payload_json` | Resposta completa da fonte |
| `quantidade_registros` | Quantas dívidas vieram |
| `ingerido_em` | Quando chegou |

### datalake_silver_dividas

Uma linha por dívida, já sem repetição. Começa vazia.

| Coluna | O que contém |
| --- | --- |
| `chave_contrato_canonica`, `instituicao`, `tipo_obrigacao`, `codigo_modalidade` | Qual é a dívida, com quem e de que tipo |
| `origem_principal` | Fonte escolhida para os valores; o Open Finance vale mais que o SCR |
| `fontes_encontradas` | Todas as fontes em que a dívida apareceu |
| `duplicata_removida` | `1` se a mesma dívida veio de mais de uma fonte |
| `criterio_apuracao` | De que dia é a informação: `ULTIMO_DIA_MES_ANTERIOR`, `OPEN_FINANCE_DATA_APRESENTACAO` ou `DATA_DA_CONSULTA` |
| `data_base` | A data em si |
| `saldo_devedor_nominal`, `valor_vincendo`, `valor_vencido`, `dias_atraso`, `parcela_mensal`, `parcelas_vincendas` | Mesmo sentido de `carteira_scr` |
| `processado_em` | Quando foi tratada |

### semantic_painel_dividas 🔒

O resumo que o painel mostra, uma linha por cálculo. Começa vazia.

| Coluna | O que contém |
| --- | --- |
| `consumidor` | Quem pediu o cálculo (ex.: `APP_PF_BANESTES`) |
| `fontes_consultadas` | Fontes usadas, conforme as autorizações |
| `salario_mensal` | Renda usada na conta |
| `divida_total_consolidada`, `total_vincendo`, `total_vencido` | Soma das dívidas, o que vai vencer e o que já venceu |
| `parcela_mensal_consolidada` | Soma das parcelas do mês |
| `comprometimento_renda_bps` | Parcelas divididas pela renda |
| `capacidade_mensal_residual` | Renda menos parcelas |
| `alerta_40_pct` | `1` se o comprometimento chegou a 40% |
| `possui_atraso`, `maior_atraso_dias` | Se há atraso e qual é o maior |
| `flag_vulnerabilidade` | Nível de risco do painel: `BAIXA`, `MODERADA` ou `ALTA` |
| `duplicatas_removidas` | Quantas dívidas repetidas foram retiradas |
| `assinatura_fontes` | Muda quando muda o dia, uma autorização ou uma dívida; evita reusar cálculo velho |
| `calculado_em` | Quando foi calculado |

**Atenção:** `flag_vulnerabilidade` não é o “cliente vulnerável” da Resolução 602. Quem define isso é o Squad 2, em `avaliacoes_cliente`.

### evidencias_painel_dividas 🔒

Prova de cada consulta e de cada simulação. Começa com 1: a simulação do Pix do cliente 112.

| Coluna | O que contém |
| --- | --- |
| `consumidor` | Quem pediu |
| `acao` | `CONSULTA_PAINEL`, `EVOLUCAO_PAINEL` ou `SIMULACAO_CREDITO` |
| `resumo_json` | O que foi mostrado ao cliente; na simulação, inclui valor, prazo, taxa e parcela |
| `alertas_json` | Alertas exibidos |

## Squad 4: Ofertas

### ofertas

Cada oferta que o banco ou o cliente tentou abrir, inclusive as bloqueadas. Começa vazia: ainda falta o código que grava.

| Coluna | O que contém |
| --- | --- |
| `tipo_oferta` | Modalidade oferecida |
| `iniciativa` | Quem começou: `BANCO` ou `CLIENTE`; a busca do próprio cliente não é bloqueada (602, art. 4º, § 4º) |
| `canal` | `APP`, `EMAIL`, `SMS`, `TELEFONE`, `GERENTE` ou `PIX` |
| `valor`, `quantidade_parcelas`, `taxa_juros_mensal` | Condições da oferta |
| `id_contrato_origem` | Contrato antigo, em caso de renegociação |
| `valor_dinheiro_novo` | Quanto entra de dinheiro novo; para vulnerável, precisa ser zero |

### decisoes_oferta 🔒

A resposta para cada oferta e o motivo. Começa vazia: ainda falta o código que grava.

| Coluna | O que contém |
| --- | --- |
| `id_oferta` | Oferta analisada; liga com `ofertas` |
| `id_avaliacao` | Avaliação usada; liga com `avaliacoes_cliente` |
| `resultado` | `PERMITIR`, `SUPRIMIR` (bloquear) ou `ALERTAR` |
| `codigo_motivo` | Motivo (ex.: `CLIENTE_NAO_AUTORIZOU`, `FORA_DO_PERFIL`) |
| `artigo` | Artigo da norma que sustenta a decisão |
| `respostas_json` | O que os outros squads responderam naquele momento |
| `versao_regra` | Versão da regra usada |

## Squad 5: Contratos e Pix

O contrato em si fica em `emprestimos`. Aqui fica só a devolução.

### devolucoes_pix 🔒

Pix pago com crédito que foi devolvido, no todo ou em parte. Começa vazia: ainda falta o código que grava.

| Coluna | O que contém |
| --- | --- |
| `codigo_e2e_pix` | Código do Pix original |
| `id_emprestimo` | Contrato que recebe o abatimento; liga com `emprestimos` |
| `valor_devolvido` | Quanto voltou |
| `valor_abatido` | Quanto foi descontado da dívida; nunca passa do devolvido |
| `motivo` | `PEDIDO_RECEBEDOR` ou `MED` (devolução por fraude) |

## Regras e relógio

### parametros_regras

Os limites usados nas contas, em um lugar só. Começa com 11. Para mudar um limite, mude aqui, nunca dentro do código.

| Coluna | O que contém |
| --- | --- |
| `codigo` | Nome do limite; identifica a linha |
| `valor`, `unidade` | O número e a medida: `CENTAVOS`, `BPS`, `HORAS`, `DIAS`, `MESES`, `ANOS` ou `FATURAS` |
| `descricao` | O que o limite significa |
| `situacao` | `NORMA` (está na resolução) ou `PROVISORIO` (falta aval) |
| `fonte` | Artigo ou origem do número |
| `versao` | Versão do valor |

**Conteúdo de hoje:**

| Código | Valor | Situação |
| --- | --- | --- |
| `ALERTA_COMPROMETIMENTO` | 40% da renda | Norma |
| `GUARDA_EVIDENCIA` | 5 anos | Norma |
| `FATURAS_ROTATIVO` | 3 faturas | Norma |
| `JANELA_ROTATIVO` | 6 meses | Norma |
| `ATRASO_PERSISTENTE` | 90 dias | Norma |
| `RENOVACAO_AUTORIZACAO` | 12 meses | Norma |
| `AVISO_REVOGACAO` | 6 meses | Norma |
| `CARENCIA_PIX` | 24 horas | Norma |
| `MINIMO_EXISTENCIAL` | R$ 600,00 | Provisório |
| `IDADE_ATENCAO` | 60 anos | Provisório |
| `VALIDADE_SIMULACAO` | 24 horas | Provisório |

### relogio_demo

A data simulada do sistema. Tem sempre 1 linha.

| Coluna | O que contém |
| --- | --- |
| `id` | Sempre `1` |
| `offset_horas` | Quantas horas o relógio foi adiantado a partir de 01/07/2027 |

## Os 12 clientes de teste

Cada cliente foi montado para provar uma regra. A última coluna é a resposta que o motor de ofertas deve dar quando estiver pronto.

| Cliente | O que tem no banco | Resposta esperada |
| --- | --- | --- |
| 101 | Empresário, nunca escolheu preferências | Permitir |
| 102 | Recusou Crédito Pessoal | Bloquear |
| 103 | Autônomo; a oferta é de Empréstimo CLT | Bloquear: fora do perfil |
| 104 | Dívida vencida há 89 dias em outro banco | Alertar |
| 105 | Dívida vencida há 90 dias em outro banco | Bloquear: vulnerável sem autorização |
| 106 | 2 faturas no rotativo em 6 meses | Permitir |
| 107 | 3 faturas no rotativo ou parceladas; autorizou renegociar | Permitir a renegociação sem dinheiro novo |
| 108 | Sobra menos que o mínimo por mês; autorizou Crédito Pessoal | Bloquear: dinheiro novo para vulnerável |
| 109 | Com a nova parcela, compromete 39% da renda | Permitir |
| 110 | Com a nova parcela, compromete 40% da renda | Alertar, sem bloquear |
| 111 | Autorizou crédito no Pix há 23 horas | Bloquear: falta 1 hora |
| 112 | Autorizou crédito no Pix há 25 horas; tem um Pix de R$ 600,00 no crédito | Permitir |

O resultado completo, com motivo e artigo, está em [docs/contratos-dos-squads.md](../docs/contratos-dos-squads.md).
