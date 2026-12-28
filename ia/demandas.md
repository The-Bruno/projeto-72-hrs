# O que falta em cada squad

Situação em 28/12/2026, conferida no código. Ela muda a cada entrega: rode `python tools/placar.py` para ver a de agora. O placar conta só o que falta, por isso um squad pode aparecer com zero e já ter muita coisa pronta.

## Situação

| Squad | Demanda | Situação | Quem exige |
| --- | --- | --- | --- |
| 1 | Preferências por modalidade, ao entrar e no menu | Pronto | 602, art. 4º |
| 1 | Revogação na hora e histórico de 5 anos | Pronto | 602, arts. 7º e 9º |
| 1 | Crédito no Pix com espera de 24 horas | Pronto | 603, art. 15-F |
| 1 | Cartão de crédito na lista de preferências | Não iniciado | 602, art. 5º |
| 1 | Autorização do vulnerável: uma por vez, por 12 meses | Não iniciado | 602, art. 5º |
| 1 | Aviso semestral sobre o direito de revogar | Não iniciado | 602, art. 7º |
| 2 | Perfil × produto | Iniciado | 602, art. 8º |
| 2 | Quatro critérios de vulnerabilidade, com registro | Não iniciado | 602, arts. 6º e 9º |
| 3 | Painel com Open Finance, SCR, filtros e gráficos | Pronto | 601, arts. 3º e 4º |
| 3 | Simulador e alertas, inclusive o de 40% | Pronto | 601, arts. 5º a 7º |
| 3 | Cartão e cheque especial do próprio banco | Não iniciado | 601, art. 4º |
| 3 | Atalho do Painel para o contrato | Não iniciado | 601, art. 4º, § 3º |
| 4 | Motor que permite, suprime ou alerta | Não iniciado | 602, arts. 4º, 5º e 8º |
| 4 | Registro de cada decisão por 5 anos | Não iniciado | 602, art. 9º |
| 4 | Mesma decisão em todos os canais | Não iniciado | 602, art. 3º |
| 5 | Consulta de contratos e parcelas | Pronto | Escopo do projeto |
| 5 | Trava sem simulação e ciência, no Saque FGTS | Pronto | 601, art. 6º |
| 5 | Pix no crédito vira contrato | Iniciado | 601, arts. 5º e 6º |
| 5 | Área de consulta do Pix no crédito | Iniciado | 603, art. 15-N |
| 5 | Devolução do Pix abate a dívida | Não iniciado | 603, art. 41-A |
| 5 | DDC, amortização e liquidação antecipada | Não iniciado | 601, art. 4º, § 3º |

As demais modalidades (Consignado, Crédito Pessoal, CLT, Antecipação, Veículos e Renegociação) são extras: nenhuma norma exige contratá-las no app.

## Quem depende de quem

- O **Squad 2** usa o Painel do Squad 3 para saber parcelas e maior atraso.
- O **Squad 1** consulta o Squad 2 para saber se o cliente é vulnerável.
- O **Squad 4** junta as respostas dos Squads 1, 2 e 3.
- O **Squad 5** usa a simulação do Squad 3. O contrato ou a devolução que ele grava muda o Painel e as próximas decisões.

Ninguém espera ninguém: o que não está pronto já responde no formato final, com `"exemplo": true`.

## Squad 1: Consentimento

Branch `squad-1-consentimento`, pasta `app/squads/s1_consentimento/`.

- **Cartão e renegociação na lista:** acrescentar em `OFFER_CATALOG` (`regras.py`) e em `offerCatalog` (`app.js`).
- **Cliente vulnerável:** em `record_offer_preferences`, consultar a avaliação do Squad 2, recusar mais de uma autorização por envio e gravar `valida_ate` com 12 meses.
- **Vencimento:** em `get_offer_preferences`, tratar autorização vencida como não autorizada e permitir renovar antes do fim.
- **Aviso semestral:** função que grava em `avisos_cliente`, chamada quando o relógio avança. A chamada em `advance_demo_clock` é do Tech Lead.

**Pronto quando:** autorização vencida ou revogada bloqueia a oferta na hora (4 testes).

## Squad 2: Perfil

Branch `squad-2-perfil`, arquivo principal `app/squads/s2_perfil/avaliacao.py`.

- **Buscar o Painel:** em `rotas.py`, chamar `GET /api/v1/capacidades/painel-dividas/{id}` com `transport.call`. Parcelas e atraso vêm em `resumo_gold`.
- **Avaliar:** em `avaliar_cliente`, aplicar os quatro critérios de [normas.md](normas.md), com limites de `self.regra(...)`.
- **Perfil × produto:** completar Veículos, Crédito Pessoal, Imobiliário e Pix no crédito, que hoje aceitam qualquer cliente.
- **Gravar** cada avaliação em `avaliacoes_cliente` e devolver `"exemplo": false`.

Sem autorização do SCR ou do Open Finance, o banco não enxerga atraso em outra instituição. Não consulte a fonte sem autorização para contornar isso.

**Pronto quando:** os 12 clientes dão o resultado do gabarito, e o cliente 104 vira vulnerável ao avançar um dia (15 testes).

## Squad 3: Painel

Branch `squad-3-painel`, pasta `app/squads/s3_painel/`. As dívidas próprias ficam em `app/nucleo/dividas.py`, mexido junto com o Tech Lead.

- **Cartão:** em `dividas_core`, somar o que falta pagar das faturas, com `tipo_obrigacao` `CARTAO_POS_PAGO` e uma chave por cartão.
- **Cheque especial:** o mesmo com `cheque_especial_usado`, da tabela `contas`.
- **Atalho:** em `debtDetails` (`app.js`), abrir o contrato a partir da dívida do próprio banco.

Painel, gráfico e simulador já leem `dividas_core`: a dívida nova aparece nos três.

**Pronto quando:** toda dívida nova aparece no Painel e muda o comprometimento (3 testes, 2 já passam).

## Squad 4: Ofertas

Branch `squad-4-ofertas`, arquivo principal `app/squads/s4_ofertas/decisao.py`.

- **Buscar:** em `rotas.py`, chamar avaliação (Squad 2), preferências (Squad 1) e simulação (Squad 3).
- **Decidir:** aplicar as seis perguntas de [normas.md](normas.md), na ordem, e devolver resultado, motivo e artigo.
- **Gravar:** `ofertas` e `decisoes_oferta` na mesma transação, inclusive quando suprimir, com guarda de 5 anos.
- **Canais:** app, e-mail e gerente usam a mesma rota e mudam só o campo `canal`.

Motivos usados no gabarito: `SEM_IMPEDIMENTO`, `CLIENTE_NAO_AUTORIZOU`, `FORA_DO_PERFIL`, `DIVIDA_VENCIDA`, `VULNERAVEL_SEM_AUTORIZACAO`, `RENEGOCIACAO_VANTAJOSA`, `DINHEIRO_NOVO_PARA_VULNERAVEL`, `COMPROMETIMENTO_40_PCT` e `CARENCIA_24H`.

**Pronto quando:** a mesma oferta tem a mesma decisão em todos os canais (19 testes).

## Squad 5: Contratos e Pix

Branch `squad-5-contratos`, pasta `app/squads/s5_contratos/`.

- **Pix vira contrato:** em `transfer` (`regras.py`), exigir `id_simulacao` e `ciente_condicoes` no cartão e chamar `registrar_contrato` com `codigo='CREDITO_NO_PIX'`, `creditar_em_conta=False`, `codigo_e2e_pix` e `db=db`.
- **Tela do Pix:** mostrar simulação e ciência antes de confirmar.
- **Área de consulta:** tela com `GET /api/v1/clientes/{id}/pix-credito`, que já responde.
- **Devolução:** em `devolver_pix` (`pix_credito.py`), tudo em uma transação: abater parcelas, quitar se zerar, devolver limite do cartão, tirar o valor de quem recebeu e gravar em `devolucoes_pix`.
- **Contrato:** mostrar o DDC e permitir amortizar ou quitar antes do prazo.

Dois testes antigos ainda pagam Pix no cartão sem simulação e precisam mudar junto: os que começam com `test_ca111` (`tests/test_acceptance_sdd.py`) e `test_ca112` (`tests/test_browser.py`).

**Pronto quando:** devolver R$ 500,00 do Pix de R$ 600,00 do cliente 112 deixa a dívida em R$ 100,00 (4 testes).
