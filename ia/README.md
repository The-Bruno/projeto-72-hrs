# Contexto do projeto para assistentes de IA

Leia este arquivo antes de responder sobre o projeto ou mudar o código. Ele diz o que o sistema é, quais regras nunca mudam e onde está cada resposta.

## O projeto em poucas linhas

- É um **simulador bancário** para demonstrar as Resoluções BCB **601**, **602** e **603**, de prevenção ao superendividamento de pessoas físicas.
- Tem um app de celular na tela, as APIs por trás dele e um painel que mostra cada chamada HTTP (Raio-X e Fluxo).
- O trabalho é dividido entre **5 squads**. Cada um responde por uma capacidade e por uma pasta do código.
- Todos os dados são **fictícios**. O repositório é público.
- Stack: Python 3.11+, FastAPI, Pydantic, SQLite, JavaScript puro e Chart.js. Roda no Google Colab ou no computador.

## O que ler para cada tarefa

| Vou... | Leia |
| --- | --- |
| Entender ou aplicar uma regra das resoluções | [normas.md](normas.md) |
| Escrever ou revisar código | [arquitetura.md](arquitetura.md) |
| Consultar ou gravar no banco | [banco-de-dados.md](banco-de-dados.md) |
| Saber o que falta e o que é de cada squad | [demandas.md](demandas.md) |
| Ver o formato exato de uma resposta entre squads | [docs/contratos-dos-squads.md](../docs/contratos-dos-squads.md) |
| Criar uma modalidade de crédito | [docs/guia-devs-modalidades.md](../docs/guia-devs-modalidades.md) |
| Saber o que mudou em relação ao protótipo original | [MUDANCAS.md](../MUDANCAS.md) |

**Se dois textos discordarem,** vale esta ordem: texto oficial da resolução, código e testes atuais, `docs/contratos-dos-squads.md`, esta pasta. As pastas `sdd/` e `validation/` e os documentos na raiz contam a história do protótipo: citam tabelas, rotas e valores que já mudaram. Use-os como histórico, não como regra atual.

## Regras que não se quebram

1. **Dinheiro é inteiro em centavos** no banco e nos cálculos, e texto com duas casas na API (`"1500.00"`). Nunca `float`.
2. **A data vem do relógio do projeto** (`stamp()`, `relogio.hoje()`), nunca de `datetime.now()`.
3. **Limite de regra vem da tabela** `parametros_regras`, com `self.regra(db, 'CODIGO')`. Nada de número fixo no código.
4. **Alerta não é bloqueio.** Chegar a 40% da renda avisa o cliente; ele decide.
5. **Contrato só nasce com simulação e ciência do cliente**, sempre por `registrar_contrato`.
6. **Registro de prova só recebe linha nova.** Nunca edite nem apague consentimento, avaliação, decisão, devolução ou evidência.
7. **Um squad chama o outro pela API**, com `transport.call`. Não lê as tabelas dele direto.
8. **Cada squad mexe na própria pasta.** `app/nucleo/`, `app/schema.sql`, `app/database.py` e `app/main.py` são do Tech Lead.
9. **Formato de resposta é contrato.** Só muda depois de combinar com quem consome.
10. **Nenhum dado real** entra no código, nos testes ou no banco: nem pessoa, nem conta, nem senha ou chave.

## Como trabalhar aqui

1. Confirme a branch e o squad da tarefa. A `main` só recebe código por pull request.
2. Leia o código que vai mudar e o teste de aceite do squad em `tests/aceite/`.
3. Faça a menor mudança que resolve. Não reescreva o que já funciona nem crie dependência nova sem necessidade.
4. Rode os testes. Só diga que terminou quando eles passarem.
5. Ao concluir uma resposta de exemplo, devolva `"exemplo": false`. Isso liga os testes de aceite daquela parte.
6. Se a mudança alterar uma resposta combinada, rode `python tools/gerar_contratos.py`.

```bash
pip install -r requirements.txt -r requirements-test.txt
python -m pytest -q --ignore=tests/test_browser.py   # rápido, sem navegador
python -m pytest -q                                  # completo; exige: python -m playwright install chromium
python tools/placar.py                               # o que falta em cada squad
```

## Como responder a quem pergunta

- **Cite o artigo** ao falar de regra (ex.: "602, art. 5º, § 1º"). Se a norma não diz, fale que não diz.
- **Separe norma de escolha do projeto.** Em `parametros_regras`, `NORMA` está na resolução e `PROVISORIO` ainda espera aval de uma área do banco.
- **Não chame de pronto** o que responde com `"exemplo": true`.
- **Não invente** tabela, rota, artigo ou número. Confira no código ou diga que não achou.
- O simulador é uma demonstração. Ele não atesta conformidade de um sistema real.

## Confusões comuns

| Parece | Mas é |
| --- | --- |
| `flag_vulnerabilidade`, no Painel, diz se o cliente é vulnerável | É só o nível de risco do Painel. O cliente vulnerável da 602 sai da avaliação do Squad 2 |
| Cliente que nunca escolheu preferências não pode receber oferta | Pode, se não for vulnerável (602, art. 4º, § 1º). Só recusa ou revogação impede |
| Cliente vulnerável não pode tomar crédito | A restrição é sobre a **oferta ativa** do banco. A busca iniciada pelo cliente não é bloqueada |
| Fatura no rotativo é dívida vencida | É saldo financiado. Conta para o critério do rotativo, não para o de atraso |
| Usar o cheque especial no Pix exige a autorização da 603 | Não exige: a 603 deixa esse caso de fora (art. 7º-A, parágrafo único) |
| Parcela do Saque FGTS pesa na renda do mês | Sai do saldo do FGTS. No projeto, tem peso zero na renda |
| `registrado_em` e `ocorrido_em` são a mesma data | `ocorrido_em` é a data simulada; `registrado_em` é a hora real da gravação |
| Testes pulados são erro | Em `tests/aceite/`, pulado quer dizer que a regra ainda é resposta de exemplo |
