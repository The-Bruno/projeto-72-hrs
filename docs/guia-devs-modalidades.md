# Guia para implementar uma modalidade de crédito

Uma modalidade = **um arquivo** em `app/modalidades/`, copiado do molde. Ninguém precisa editar `app/main.py`, o banco ou o Painel.

## Quem faz o quê

| Squad | Arquivos | Nome usado no guia antigo |
| --- | --- | --- |
| Squad 1 | `antecipacao_credito.py`, `emprestimo_clt.py` | Dev 1 |
| Squad 2 | `renegociacao.py`, `financiamento_veiculos.py` | Dev 3 (veículos) |
| Squad 3 | `consignado.py`, `credito_pessoal.py` | Dev 2 |
| Depois do desafio | `credito_imobiliario.py` | Dev 3 |

Pronta para consulta: `saque_fgts.py`.

## Passo a passo

1. Crie sua branch a partir da `main` atualizada.
2. Leia o topo do seu arquivo: ele lista as regras da modalidade.
3. Copie o conteúdo de `app/modalidades/_template.py` para ele e troque `CODIGO`, `NOME`, `SLUG` e a função `elegivel`.
4. Suba o servidor e teste em `/docs`:

```bash
pip install -r requirements.txt -r requirements-test.txt
BANESTES_CENARIOS=1 uvicorn app.main:create_app --factory --reload --port 8000
```

5. Escreva seus testes em `tests/test_modalidade_<nome>.py` e rode `pytest`.

## Exemplo real (Consignado, cliente 2)

`POST /api/v1/clientes/2/consignado/simular`, com o cabeçalho `X-Cliente-ID: 2`:

```json
{ "valor_solicitado": "5000.00", "quantidade_parcelas": 12 }
```

Resposta: taxa `0.0135`, parcela `454.13`. O comprometimento fica em `7.57`% sem Open Finance e SCR e em `17.57`% com os dois autorizados. Quando falta uma fonte, `painel_parcial` vem `true`.

`POST /api/v1/clientes/2/consignado/contratar`:

```json
{
  "id_simulacao": "o valor devolvido em /simular",
  "id_conta_destino": 3,
  "valor_solicitado": "5000.00",
  "quantidade_parcelas": 12,
  "ciente_condicoes": true
}
```

Recusas que a base já faz: sem ciência (`422 VALIDACAO`), sem simulação (`422 SIMULACAO_NECESSARIA`), condições diferentes (`422 SIMULACAO_DIVERGENTE`), simulação vencida (`409 SIMULACAO_VENCIDA`) ou já usada (`409 SIMULACAO_JA_CONTRATADA`).

## Regras que valem para todas

- Toda simulação passa por `painel-dividas/{id}/simular` (601, art. 5º).
- Alerta não é bloqueio. Aos 40% o cliente é avisado e decide (601, art. 7º).
- Dinheiro nunca usa `float`: `m.Money` (`"1500.00"`), `cents()` e `reais()`.
- Data do sistema vem de `app.nucleo.relogio`, nunca de `datetime.now()`.
- Não grave direto em `emprestimos`: use `registrar_contrato`. O banco recusa contrato sem simulação e ciência.
- Campo novo na entrada (como `valor_bem`) precisa ser liberado em `safe_body()`, em `app/http.py`, para aparecer no Raio-X.

## Antes do pull request

- [ ] Cliente que não pode contratar recebe `422`, com mensagem que ele entenda.
- [ ] A simulação mostra parcela, total, peso na renda e alertas.
- [ ] O contrato aparece em Meus Contratos, no extrato e no Painel de Dívidas.
- [ ] `pytest` passa inteiro.
- [ ] Só o seu arquivo e os seus testes mudaram.
