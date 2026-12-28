# O que mudou nesta versão

Cópia de trabalho feita a partir do commit `b8c8418` de `jorgyan-lab/desafio-72-hrs-v2`. O repositório original não foi alterado. Para levar ao GitHub, o autor aplica `base-corrigida.patch` em uma branch e revisa:

```bash
git checkout -b base-corrigida b8c8418
git apply --index base-corrigida.patch
```

## Erros corrigidos

| # | Antes | Agora |
| --- | --- | --- |
| 1 | A parcela anual do FGTS entrava como mensal: Mariana ia de 10% para 113,11% da renda | FGTS é descontado do saldo do FGTS e não pesa na renda mensal: continua em 10% |
| 2 | O Painel mostrava R$ 108,03 de juros num FGTS que custa R$ 1.662,10 | Painel e contratação usam a mesma conta |
| 3 | Depois de revogar Open Finance e SCR, os dados ainda eram usados | A revogação vale na consulta seguinte |
| 4 | Conectar uma fonte não atualizava a simulação: seguia 2,5%, e o certo era 50% | O cálculo é refeito quando muda o dia, uma autorização ou uma dívida |
| 5 | O contrato não guardava a ciência do cliente nem a simulação que ele viu | O banco recusa contrato sem simulação e ciência |
| 6 | O atraso ficava parado: 60 dias depois, ainda 45 | O atraso é contado pela data: 45 vira 105 |
| 7 | O histórico do gráfico era inventado por fatores fixos | O gráfico lê a posição gravada no fim de cada mês |
| 8 | Contratar duas vezes a mesma simulação criava dois contratos | Cada simulação vira um contrato só; o FGTS também não é bloqueado em dobro |
| 9 | O aviso dizia que a espera de 24 horas só valia em produção | O texto diz o que o sistema faz |
| 10 | `BLOQUEADO_RISCO` aparecia sem bloquear nada | Virou `ALERTA_RISCO`: a 601 pede alerta |
| 11 | Data real e data simulada se misturavam, e reiniciar voltava no tempo | Um relógio só, salvo no banco. A hora real da gravação fica em `registrado_em` |
| 12 | O banco aceitava contrato de modalidade inexistente | O banco recusa |
| 13 | Os documentos citavam tabela e rota que não existem, e diziam que não há percentual na 601 | Corrigidos: o alerta de 40% está no art. 7º, IV |

Cada linha tem teste em `tests/test_correcoes.py`.

## O que foi acrescentado

- **Uma pasta por squad** em `app/squads/`, com regras e rotas separadas. Antes ficava tudo em um arquivo de 890 linhas.
- **10 tabelas** (de 22 para 32): faturas, posições mensais, avaliações, ofertas, decisões, avisos, devoluções de Pix, bloqueios do FGTS, regras e relógio.
- **Limites em `parametros_regras`**, marcados como `NORMA` ou `PROVISORIO`. Veja em `/api/v1/demo/regras`.
- **12 clientes de teste** com a resposta certa (`BANESTES_CENARIOS=1`). Veja em `/api/v1/demo/cenarios`.
- **Respostas de exemplo** para avaliação do cliente, decisão de oferta e devolução de Pix, com `"exemplo": true`.
- **Testes de aceite por squad** em `tests/aceite/`. Ficam pulados enquanto a resposta for de exemplo.
- **Molde pronto** para as modalidades: copiar, trocar quatro itens e testar.
- **Contratação junto com outra operação**: `registrar_contrato` aceita uma transação já aberta, para o Pix no crédito entrar inteiro ou não entrar.
- **Renegociação**: simulação que troca a parcela antiga pela nova e quitação do contrato antigo.
- **Cheque especial usado** em `contas` (antes o banco só guardava o limite) e cartão, cheque especial, renegociação e portabilidade aceitos como tipos de oferta.
- Menu **Opções → Avançar +30 dias**, para ver atraso e vencimentos.

## Atenção para quem já usava a versão anterior

- `/contratar` agora exige `id_simulacao`, devolvido por `/simular`.
- `/simular` do Saque FGTS no Painel aceita de 1 a 3, em anos.
- `BLOQUEADO_RISCO` passou a se chamar `ALERTA_RISCO`.
- Banco antigo é atualizado ao abrir, com cópia do original. Depois, use **Resetar Demo**: as datas antigas não combinam com o relógio simulado.
- Quatro testes antigos mudaram: a lista fixa de 35 rotas (agora confere só se nenhuma sumiu), as datas reais, o nome do alerta e a contratação do FGTS.

## Valores que ainda precisam de aval

| Regra | Valor usado | Com quem validar |
| --- | --- | --- |
| Renda mínima livre | R$ 600,00 (Decreto 11.567/2023) | Riscos e Compliance |
| Idade de atenção | 60 anos | Compliance |
| Validade da simulação | 24 horas | GECRE |
| FGTS e antecipação fora do comprometimento mensal | Sim | Riscos |
| Taxas de todas as modalidades | Fictícias | GECRE |

## O que continua faltando (demandas dos squads)

- Squad 1: cartão e renegociação nas preferências, validade de 12 meses e aviso semestral.
- Squad 2: regra real dos quatro critérios e do perfil.
- Squad 3: cartão e cheque especial do próprio banco no Painel.
- Squad 4: regra real da decisão de oferta e o registro de cada uma.
- Squad 5: Pix no cartão virar contrato, com simulação e ciência, e devolução que abate a dívida.
- Modalidades: só o Saque FGTS está implementado.
