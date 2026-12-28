# Aplicação

| Caminho | Responsabilidade |
| --- | --- |
| `main.py` | Monta o FastAPI e as rotas do núcleo. |
| `operations.py` | Junta as regras dos squads em um objeto só. |
| `squads/` | Regras e rotas de cada squad, uma pasta por squad. |
| `modalidades/` | Simular e contratar cada modalidade, um arquivo por modalidade. |
| `nucleo/relogio.py` | Data de negócio (simulada) e hora real da gravação. |
| `nucleo/calculos.py` | Taxas, parcelas e percentuais, iguais para todos. |
| `nucleo/dividas.py` | Dívidas do banco, atraso e fechamento do mês. |
| `nucleo/contratos.py` | Caminho único para contratar, com simulação e ciência. |
| `nucleo/cenarios.py` | Os 12 clientes de teste e o gabarito. |
| `database.py`, `schema.sql` | Tabelas, carga inicial e atualização de bancos antigos. |
| `http.py` | Chamadas internas e captura para o Raio-X. |
| `web/`, `templates/`, `static/` | Tela do app, embutida em uma página. |

`X-Cliente-ID` identifica o cliente da demonstração; não é autenticação. O histórico HTTP é temporário, limitado a 200 interações.
