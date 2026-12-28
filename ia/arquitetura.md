# Arquitetura e padrões de código

## Mapa

| Caminho | O que tem | Dono |
| --- | --- | --- |
| `app/main.py` | Cria o app, trata erros e tem as rotas de cliente, conta e demonstração | Tech Lead |
| `app/http.py` | Envelope da resposta, captura do Raio-X e chamadas entre rotas | Tech Lead |
| `app/models.py` | Modelos de entrada e saída, `Money`, `cents()` e `reais()` | Tech Lead |
| `app/schema.sql`, `app/database.py` | Tabelas, travas, carga inicial e atualização de banco antigo | Tech Lead |
| `app/nucleo/` | Relógio, cálculos, dívidas próprias, contratação e clientes de teste | Tech Lead |
| `app/operations.py` | Junta as regras de todos os squads em `Operations` | Tech Lead |
| `app/squads/s1_consentimento/` | Preferências de oferta e autorizações externas | Squad 1 |
| `app/squads/s2_perfil/` | Vulnerabilidade, perfil e elegibilidade | Squad 2 |
| `app/squads/s3_painel/` | Painel de Dívidas, evolução e simulador | Squad 3 |
| `app/squads/s4_ofertas/` | Decisão de oferta | Squad 4 |
| `app/squads/s5_contratos/` | Pix, contratos, parcelas, FGTS e devolução | Squad 5 |
| `app/modalidades/` | Um arquivo por modalidade de crédito | Squads 1, 2 e 3 |
| `app/static/js/app.js` | Toda a tela. É de todos: mexa só na sua parte e avise | Todos |
| `tests/aceite/` | O que cada squad precisa entregar, em forma de teste | Todos |

Em cada pasta de squad, `rotas.py` recebe a chamada e busca o que precisa em outros squads; `regras.py` (ou `avaliacao.py`, `decisao.py`, `pix_credito.py`) decide e grava. Rota nova entra no `rotas.py` do squad, sem mexer em `app/main.py`.

## Caminho de uma chamada

1. O app chama `/api/v1/...` com o cabeçalho `X-Cliente-ID`.
2. A rota confere o titular com `client(request, id_cliente)`.
3. Se precisa de outro squad, chama a rota dele com `await transport.call(...)`. É HTTP de verdade e aparece no Fluxo.
4. A regra, em `operations`, valida, calcula e grava.
5. A resposta sai no envelope `{"dados": ..., "erro": ..., "meta": ...}`.

`transport.call` já devolve o conteúdo de `dados`. Se a outra rota recusar, o erro dela sobe com o mesmo código.

```python
@router.get('/api/v1/capacidades/exemplo/{id_cliente}', response_model=m.Envelope, tags=['Exemplo'])
async def exemplo(request: Request, id_cliente: m.Id):
    client(request, id_cliente)
    painel = await transport.call(request, 'GET', f'/api/v1/capacidades/painel-dividas/{id_cliente}')
    return changed(request, operations.calcular_exemplo(id_cliente, painel), 200)
```

- `response(request, dados)`: consulta que não grava.
- `changed(request, dados, status)`: operação que grava. O status padrão é 201.

## Ferramentas prontas

| Preciso de... | Use | Onde |
| --- | --- | --- |
| Ler uma ou várias linhas | `one(db, sql, args)`, `many(db, sql, args)` | `app.database` |
| Só ler o banco | `with self.db.connect() as db:` | `app.database` |
| Gravar tudo ou nada | `with self.db.transaction() as db:` | `app.database` |
| Lançar no extrato | `self.db.ledger(...)` | `app.database` |
| Agora, em texto | `stamp()` | `app.database` |
| Hoje, meses, dias desde uma data | `relogio.hoje()`, `relogio.somar_meses()`, `relogio.dias_desde()` | `app.nucleo.relogio` |
| Hora real da gravação | `relogio.agora_real()`, só para `registrado_em` | `app.nucleo.relogio` |
| Texto para centavos e de volta | `cents("1500.00")`, `reais(150000)` | `app.models` |
| Linha do banco para a API | `dto(linha)`: converte valores, taxa e percentual | `app.nucleo.comum` |
| Recusar com motivo | `require(condicao, status, 'CODIGO', 'Mensagem.')` | `app.nucleo.comum` |
| Limite de uma regra | `self.regra(db, 'ATRASO_PERSISTENTE')` | `app.nucleo.base` |
| Guarda de 5 anos e prova | `five_years_later(data)`, `authorization_hash(linha)` | `app.nucleo.comum` |
| Taxa, parcela e cronograma | `taxa_mensal`, `parcela_price`, `cronograma` | `app.nucleo.calculos` |
| Peso da parcela na renda | `parcela_na_renda`, `bps`, `pct` | `app.nucleo.calculos` |
| Dívidas no próprio banco | `dividas_core(db, id_cliente, dia)` | `app.nucleo.dividas` |
| Contratar | `conferir_simulacao` e depois `registrar_contrato` | `app.nucleo.contratos` |

## Padrões

- **SQL sempre com `?`**, nunca montando texto com dado recebido.
- **Entrada validada por modelo** que herda de `m.Input`: campo desconhecido é recusado. Valor em dinheiro usa `m.Money`.
- **Campo novo na entrada** precisa ser liberado em `safe_body()`, em `app/http.py`, para aparecer no Raio-X.
- **Erro** tem código em maiúsculas e mensagem que o cliente entenda. Regra não atendida é `422`; estado que não permite é `409`; titular errado é `403`; não encontrado é `404`.
- **Nomes de tabela, coluna e campo** em português, sem acento. Textos da tela com acento e sem termo técnico.
- **Na tela,** texto vindo de dado passa por `esc()`.
- **Mensagem de commit** no formato `feat(perfil): classifica cliente vulnerável`.

## Contratação de crédito

1. `POST .../simular` devolve `id_simulacao`.
2. O cliente vê os resultados e confirma: `ciente_condicoes: true`.
3. `conferir_simulacao` recusa simulação ausente, de outro cliente, vencida, diferente ou já usada.
4. `registrar_contrato` grava contrato, parcelas, crédito em conta e extrato em uma transação.

Casos especiais de `registrar_contrato`:

- `creditar_em_conta=False`: o dinheiro não passa pela conta (Pix no crédito, compra de um bem).
- `db=db`: usa uma transação já aberta, para gravar junto com outra operação.
- `id_contrato_origem`: renegociação. O valor precisa ser igual ao saldo devedor, e o contrato antigo é quitado.

## Relógio simulado

Começa em `2027-07-01T09:41:00Z` e fica salvo no banco. **Opções → Avançar** muda a data, fecha os meses e marca as parcelas vencidas. Atraso, carência e validade são sempre calculados por data, nunca guardados como número fixo.

## Testes

- `tests/aceite/`: um arquivo por squad. O fixture `api` sobe um servidor com os 12 clientes de teste e volta o banco ao início a cada teste. Exemplo: `api(107, 'GET', 'capacidades/avaliacao/107')`.
- `tests/test_correcoes.py`: erros já corrigidos. Se um falhar, o erro voltou.
- `tests/rotas_base.txt`: rotas que não podem sumir.
- Não mude o gabarito em `app/nucleo/cenarios.py` para um teste passar. Se o gabarito parecer errado, avise o grupo.

## Como rodar

- **Colab:** abra `colab/squads.ipynb`, escolha a branch e rode as quatro células.
- **Computador:** veja "Executar localmente" no [README](../README.md). Para ter os clientes 101 a 112, defina `BANESTES_CENARIOS=1`.
- **Documentação das APIs:** `/docs`, com o app ligado.
