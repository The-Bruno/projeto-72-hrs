# Validação no Google Colab — 24/12/2026

Revisão executada: `eee16cd7726a1a60206e7cf48caf393395a479d0`.
Notebook: [simulador_banestes.ipynb](https://colab.research.google.com/github/jorgyan-lab/desafio-72-hrs-v2/blob/main/colab/simulador_banestes.ipynb).

## Execução observada

- Quatro células principais executadas em Google Compute Engine, Python 3.13.18, modo DEMONSTRACAO, SQLite efêmero e Drive desabilitado.
- Reexecução: checkout atualizado por `git pull --ff-only`, hash impresso na primeira célula; thread existente reutilizada, sem duplicar servidor na porta 8000.
- `serve_kernel_port_as_window(8000)` abriu o app pelo proxy Google. O aviso do próprio Colab sobre possíveis mudanças futuras de segurança do navegador foi exibido; o link funcionou nesta execução.
- CSS, JavaScript, imagens e Chart.js renderizados; login, seletor e preferências funcionaram; Swagger em `/docs` exibiu OAS 3.0 e carregou `openapi.json` pelo proxy.
- Mariana: Painel consolidou R$9.000 e R$600/mês, 10%; empréstimo Sicoob de R$24.000/12/0% resultou em R$33.000 e R$2.600/mês, 43,33%, vulnerabilidade ALTA. Contrato compartilhado OF/SCR contou uma vez.
- CHG-01: fluxo visível no login, Home Android/desktop e ações locais, explicitando ausência de HTTP; chamadas de domínio continuaram exibindo trace real.
- Pedro: Crédito pessoal de R$1.000/12 mostrou 4% → 5,26%, parcela máxima segura R$2.480 e alerta de adequação. Foram feitas apenas simulações, sem efetivar contratos nessa medição.
- Ao terminar, Resetar Demo criou nova sessão e voltou ao login de Carlos, preservando o histórico de auditoria.

## Suíte e tempos reais

Célula opcional com `EXECUTAR_TESTES=True`, instalação de requirements-test/Chromium e saída capturada/impressa:

```text
54 passed in 77.74s (0:01:17)
```

Nenhum teste pulado. `tools/validate_runtime.py` executou no mesmo kernel, com 30 ações após uma de aquecimento:

| Ambiente / transporte | p95 frontend | p95 backend |
| --- | ---: | ---: |
| Colab kernel, HTTP localhost + Chromium | 77,9 ms | 31 ms |
| Chrome do apresentador → proxy Google → FastAPI Colab | 578 ms | 27 ms |

A medição pelo proxy usou 30 ciclos reais de **Alterar simulação → Simular**, sempre R$1.000/12 para Pedro. O tempo frontend foi lido do Raio-X (`performance.now`, incluindo consulta do trace); o tempo backend veio de `response.meta.duracao_ms`. Todos os retornos foram 200. p95 é a posição `ceil(0,95 × 30)` na série ordenada. Amostras em [colab-proxy.json](colab-proxy.json). Uma amostra levou 2.000 ms; o resultado é medição dessa sessão, sem promessa de SLA. Houve uma interrupção de automação de clique, retomada após inspeção da tela, fora dos 30 intervalos HTTP registrados.

## Limites e aceite

Persistência física/restore no **Google Drive real não foi exercitada**. Backup consistente e restauração SQLite passaram nos testes isolados; isso não equivale à execução do mount/OAuth/Drive. T-33 permanece parcialmente aberta por esse cenário.

Aceites UX/EV-06 e evidências EV-01…EV-06 continuam pendentes. Validação técnica e aprovação do incremento não substituem validação de negócio/regulatória. Nenhuma evidência pessoal, token, endereço temporário do proxy ou captura bancária real foi copiado para o Git.
