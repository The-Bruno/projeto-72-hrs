# CHG-31 — Validação dos perfis demonstrativos

O [notebook no Google Colab](https://colab.research.google.com/github/jorgyan-lab/desafio-72-hrs-v2/blob/main/colab/simulador_banestes.ipynb) executou a [revisão b6cd7ae](https://github.com/jorgyan-lab/desafio-72-hrs-v2/commit/b6cd7aeb0da1663772fdf59dc176baee3c1aac1c). A API iniciou na porta 8000. O Drive e o túnel público ficaram desativados. O aplicativo abriu pelo proxy do Colab.

## Conferência pelo navegador

Após reiniciar a sessão, o cadastro antigo ainda aparecia. A confirmação em **Opções → Resetar Demo** substituiu os dados fictícios da sessão e atualizou o seletor. Em uma base nova, os três clientes já aparecem na primeira abertura. O reset substitui as movimentações anteriores.

Em **Trocar**, selecione o cliente, toque em **Entrar** e abra **Empréstimos**. Se houver contrato, toque em **Visualizar parcelas**.

| Cliente | Saldo exibido na entrada | Resultado observado |
| --- | --- | --- |
| Carlos Devedor | R$ 1.000,00 na corrente | Contrato em atraso. Uma parcela atrasada e duas pendentes, de R$ 100,00 cada. |
| Mariana Boa Pagadora | R$ 2.000,00 na corrente | Contrato quitado. Cada uma das três parcelas de R$ 100,00 mostra o pagamento um dia antes do vencimento. |
| Pedro Poupador | R$ 50.000,00 na poupança | A tela informa “Nenhum empréstimo cadastrado.” |

## Testes locais

`python -m pytest -q --tb=short` · 29 testes aprovados em 13,49 s, sem falhas ou testes ignorados. Foram 17 testes de API e banco, 8 no Chromium e 4 de notebook e persistência.

Os [cinco critérios de aceite](../sdd/changes/CHG-31-perfis-demonstrativos.md) cobrem seleção e isolamento do titular, contratos, datas, pagamentos, consulta vazia, preservação da base e reset. A suíte também verifica a conciliação dos extratos e o cenário de cliente sem conta em banco temporário.

O modelo BASICO_1 mantém 10 tabelas, 83 atributos e 17 rotas. Os perfis são exemplos fictícios. A consulta exibe a situação registrada em cada contrato. A classificação automática de risco e as funções regulatórias ficam para outros incrementos.

O roteiro, as premissas, os requisitos, as decisões, a modelagem e as APIs foram atualizados no Confluence. A arquitetura de execução e os diagramas permanecem válidos. A validação pelas áreas de negócio continua pendente.
