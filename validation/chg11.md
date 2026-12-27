# CHG-11 — Consistência de nomenclatura e decisões

Data: 25/12/2026. Autorização explícita “Aprovo” registrada antes da implementação. Entrega local, sem commit/push. [Especificação e achados](../sdd/changes/CHG-11-consistencia-nomenclatura-e-decisoes.md), [mapa exato de nomes](../sdd/changes/CHG-11-mapa-nomes.json).

## Alterações verificáveis

- Rotas, serviços, repositories e schemas de empréstimos alinhados a `emprestimos.py`; atributo `services.emprestimos`. Onze classes genéricas Operations substituídas por serviços específicos e operações de negócio com verbos em português. Identidades públicas de rotas/componentes preservadas.
- Offer e ExternalLoan separados nos módulos de ofertas/externas; evidências e consulta de auditoria distinguidas, serviço de painel identificado como Painel de Dívidas. Nenhuma substituição indiscriminada de tabelas/enums de crédito.
- Motor devolve DecisaoCredito e MotivoDecisao, sem status HTTP ou índices posicionais. Simular retorna 200 com decisão/motivos mesmo na negativa; efetivação recusada por capacidade/risco/fit retorna 422. Ofertas e formas Pix mantêm suas políticas específicas.
- UI verifica aprovação financeira, invalida proposta anterior e mostra motivos com erro=null; voltar a uma simulação invalidada não restaura o formulário de contratação. Raio-X apresenta descrições HTTP reais; Fluxo continua mostrando nós efetivamente bloqueados, preservando cadeia e isolamento de Ferramentas.
- DTO de resposta da simulação validado antes do commit de evidência/resultado; OpenAPI3.0.3 com dois exemplos completos capturados exclusivamente de seeds fictícios em banco temporário. Criação/expiração no mesmo relógio de negócio; auditoria em UTC real.

## Execuções

**Resultado final: 123 testes distintos aprovados, zero falhas/erros/pulos no consolidado final**, incluindo os dez BDD CHG11-CA-01…10 e todas as jornadas anteriores.

Execução integral `artifacts/chg11-full.xml`: 119 aprovados e quatro falhas, em 408,51s, com dois avisos de depreciação de dependências já existentes. As quatro falhas eram expectativas antigas de HTTP403/422 em simular nos CHG-02/03/04/05. Foram alteradas somente essas expectativas e acrescentadas verificações explícitas da negativa/motivo, preservando os demais testes. Nenhum código de aplicação foi alterado após o início dessa execução integral.

Reexecução dos quatro cenários afetados `artifacts/chg11-recheck.xml`: **4/4 aprovados**, em 20,87s. `artifacts/chg11-final-results.xml` reúne o resultado mais recente de cada um dos 123 testes por classe/nome: é evidência agregada da execução integral com a rechecagem, **não uma nova execução integral única**. Os relatórios brutos, inclusive falhas intermediárias, foram preservados.

Comando integral: `.\.venv\Scripts\python.exe -m pytest -q -o cache_dir=artifacts/pytest-cache-chg11-full --junitxml=artifacts/chg11-full.xml`. A rechecagem seleciona exatamente os quatro testes falhos dos CHG-02/03/04/05, com cache e XML próprios. `node --check app/static/js/app.js` e verificação documental/privacidade também concluídos.

Execuções intermediárias preservadas em artifacts:

- `chg11-first.xml`: primeiro diagnóstico, 37 aprovados e seis falhas; quatro expectativas de domínio antigas, uma expectativa HTTP antiga e compatibilidade do schema null com OpenAPI3.0. Corrigidas.
- `chg11-core.xml`: 43 testes de domínio/schemas/HTTP aprovados.
- `chg11-bdd.xml`: sete aprovados e três ajustes identificados: nullable no conversor OpenAPI, default da chave de idempotência na fixture de replay e seletor de navegação do novo teste.
- `chg11-bdd-final.xml`: dez BDD aprovados antes dos últimos guardas defensivos e início da suíte completa. A suíte completa repete esses cenários sobre o código final.

## Integridade e limites

Comparação binária com snapshot anterior confirma CSS, HTML, DDL, imagens, fontes/vendor, cálculo financeiro compartilhado e notebook preservados. Novo overlay de contrato permite exatamente três operações alteradas e cinco novos componentes; componentes públicos anteriores continuam idênticos. Overlay de recursos autoriza somente app.js, mantendo as referências históricas.

Os testes trabalham em bancos temporários. O cenário de replay usa um registro idempotente sintético no formato anterior (403), verificando que reabrir o banco devolve o corpo/status originais sem reescrever evidências. Não representa execução em banco bancário real. Testes existentes também verificam concorrência, rollback por falha da auditoria, importações sem efeitos colaterais, geometria, teclado, JSON/documentação e proxy Colab simulado.

Inspeção visual: `artifacts/browser/chg11-negativa-200.png` mostra Carlos com motivo de vulnerabilidade, HTTP200, ausência de contratação e nó bloqueado. Não foi realizado novo teste no Colab/Drive reais. Versão remota permanece anterior porque nenhuma publicação foi solicitada nesta rodada. As seis evidências de áreas continuam pendentes; resultados técnicos não equivalem a esses aceites.

Constituição preservada, SHA-256 `5c0a566f0367124c8a52fdad3168236e9b1ba9a6c2d19bfda227c602a6015a06`. AGENTS.md, material-apoio/ e bancos operacionais continuam ignorados. Replays históricos conservam os códigos antigos deliberadamente; novas requisições usam o contrato novo.
