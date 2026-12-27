# Evidências regulatórias do simulador

O CHG-28 substitui a guarda automática por uma política explícita em `app/infrastructure/audit/policy.py`. Classificação técnica, exclusão de execução, autorização e idempotência permanecem independentes da decisão de auditoria.

| Procedimento realizado | Guarda demonstrada | Comprovação |
| --- | --- | --- |
| Salvar/alterar/revogar escolhas de ofertas | BCB602, art.9/CapítuloIII | Escolha e versão, autorização Pix quando presente |
| Avaliação efetiva de oferta ativa | BCB602, art.9/CapítuloIII | Governança, capacidade/adequação e resultado |
| Painel, simulação e avaliação de crédito | BCB601, art.8 | Snapshot, fontes/regras e decisão/medidas realmente executadas |
| Consentimento de fontes na jornada | Procedimento do painel; vínculo específico do SCR quando usado | Decisão versionada e identificação da autorização utilizada |
| Consulta efetiva SCR | CMN5.037, art.12§3º | Marco vinculado à autorização; cinco anos desde a última consulta |
| Contratação/crédito no Pix e cartão | Procedimento de crédito aplicável | Ciência/condições existentes e vínculo financeiro |

Entrada no app, navegação, leitura de preferências/parcelas/contratos/notificações, documentação, auditoria e reset não produzem uma nova prova de cinco anos. Pix com saldo mantém dados financeiros e recibos idempotentes sem receber essa classificação automaticamente. Ler formas de pagamento pode executar avaliações reais de crédito: essas avaliações têm provas próprias; a leitura não cria uma cópia adicional.

`auditoria.registrada=true` identifica a criação da prova no resultado daquela execução; `aplicavel=true, registrada=false` pode indicar referência a prova já existente. Replays devolvem o recibo original sem nova gravação. Sem aplicabilidade, identificadores/datas/hash/política são nulos. A interface mostra badge apenas quando existe uma evidência identificada. Uma indisponibilidade pode indicar obrigação de prova sem prova criada; isso não exibe um badge de guarda confirmada.

`fundamentos` identifica norma/artigo/procedimento. `retencao_ate` pertence ao documento original imutável; `retencao_efetiva_ate` considera também marcos posteriores. `audit_marcos_retencao`, da infraestrutura de Auditoria, preserva os fatos da consulta SCR sem reescrever hashes/assinaturas anteriores. Retry do mesmo recibo não cria outra consulta; nova consulta efetiva registra outro marco. Legados mantêm seus documentos; metadados novos ausentes não são retroativamente inventados.

O prazo é mínimo, não uma ordem de apagar tudo ao completar cinco anos. Este CHG não implementa expurgo nem uma tabela universal de prazos bancários. As resoluções601/602/603 têm vigência diferida e o protótipo demonstra suas jornadas antecipadamente; controles matemáticos, carência abreviada e integrações sintéticas permanecem identificados como demonstração. Não há certificação de conformidade de produção nem evidência fictícia de conversa com as áreas.

Atualizar o software não reseta o SQLite. A migração6 cria apenas vínculos de retenção e conserva documentos, hashes, contratos e recibos anteriores. No Colab, reinicie a sessão sem excluir os arquivos e execute as quatro células principais. O gerador/notebook exige reinício quando detecta módulos antigos carregados, antes de atualizar o clone. Persistência além da vida do runtime exige Drive habilitado; a cópia local sozinha não dura cinco anos garantidamente.

Fundamentos primários e critérios de aceite: [CHG-28](../sdd/changes/CHG-28-auditoria-obrigatoria-e-publicacao-colab.md).
