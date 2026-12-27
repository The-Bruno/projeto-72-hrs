# CHG-15 — Remover o resumo da interação do Fluxo

Data: 26/12/2026 · Estado: **aprovado, implementado e validado localmente**.

O usuário perguntou sobre a utilidade de “Chamadas de API desta interação / Interação: …”. Após a recomendação de retirar esse bloco da apresentação e conservar o identificador nos detalhes técnicos, autorizou explicitamente: **“Remova”**. Escopo registrado antes do código; dispensa nova aprovação para a mesma remoção já autorizada.

## Objetivo e requisitos

RF-55 / CA-55: retirar o bloco azul de resumo do Fluxo em todos os estados (inicial, navegação local, chamada HTTP, reset e indisponibilidade do trace). Manter o título do painel, a descrição e os cards das chamadas reais, com sua ordem, hierarquia, status, animação e inspeção. Identificadores permanecem no estado técnico, nos contratos JSON e no histórico; não são apagados nem recalculados.

## Critérios BDD

- **Dado** a página inicial ou uma navegação local, **quando** o Fluxo for renderizado, **então** o bloco de resumo e seu identificador não aparecem, sem chamadas inventadas ou erros JavaScript.
- **Dado** uma interação que gera chamadas HTTP, **quando** os cards forem atualizados, **então** as chamadas continuam ordenadas e inspecionáveis, com os identificadores disponíveis no JSON e sem o bloco retirado.
- **Dado** ferramentas, histórico, reset ou indisponibilidade do trace, **quando** a interface atualizar o Fluxo, **então** não tenta escrever nos elementos removidos; mantém isolamento de ferramentas/histórico e não inventa chamadas quando o trace falha.
- **Dado** desktop, móvel e recursos inline, **quando** a interface for exibida, **então** conserva legibilidade, painel permanente e navegação acessível.

## Plano e impacto

Remover `.flow-context` do template, as seis atribuições aos elementos `flow-context-title`/`flow-correlation` e os estilos exclusivos (inclusive em media queries). Preservar `flowContext`, `interacao_id`, `correlation_id`, trace, polling e tratamento técnico de falhas. Atualizar testes antigos que exigiam os elementos e o snapshot de isolamento para observar a identidade real da interação, além do manifesto incremental de assets.

Sem alteração de API, envelope, domínio, DDL, persistência, retenção, notebook ou Constituição. Precedência apenas sobre a presença desse bloco visual nas versões anteriores; CHG-14 permanece concluído e histórico.

## Tarefas

- [x] T-134 — Registrar aprovação e sincronizar os documentos-base antes do código. RF-55.
- [x] T-135 — Remover bloco, atribuições e estilos exclusivos. RF-55.
- [x] T-136 — Atualizar referências e validar fluxo, ferramentas, reset, falhas, geometria e inline. CA-55.
- [x] T-137 — Inspecionar captura e registrar resultados/limites. Constituição preservada; entrega local sem commit/push.

Validação: **36 testes aprovados**, sintaxe JS válida e captura inspecionada. [Evidências e limites](../../validation/chg15.md).
