# Instruções para o GitHub Copilot

Este é um simulador bancário fictício das Resoluções BCB 601, 602 e 603, dividido entre 5 squads. Leia `ia/README.md` antes de sugerir mudanças. Ele aponta para as normas, a arquitetura, o banco de dados e as demandas.

Regras que valem sempre:

- Dinheiro é inteiro em centavos (`cents()`, `reais()`), nunca `float`.
- Data vem de `stamp()` ou `relogio.hoje()`, nunca de `datetime.now()`.
- Limite de regra vem de `self.regra(db, 'CODIGO')`, nunca de número fixo no código.
- Aos 40% da renda o cliente é alertado; a contratação não é bloqueada.
- Contrato só é gravado por `registrar_contrato`, com simulação e ciência do cliente.
- Registro de prova só recebe linha nova: não edite nem apague.
- Um squad chama o outro com `transport.call`, sem ler as tabelas dele.
- Cada squad mexe só na própria pasta, em `app/squads/`.
- Nenhum dado real entra no código, nos testes ou no banco.
