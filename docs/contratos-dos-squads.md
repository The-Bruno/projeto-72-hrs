# Formato combinado entre os squads

Gerado por `python tools/gerar_contratos.py` com respostas reais. Toda resposta vem em `{"dados": ..., "erro": ..., "meta": ...}`; abaixo aparece só `dados`.

Resposta com `"exemplo": true` ainda não tem a regra real. O formato já vale: quem depende dela pode programar agora. Ao concluir, o squad dono devolve `false` e os testes de aceite passam a cobrar o resultado.

Mudança de formato se combina antes com quem consome.


## Squad 1 · Preferências do cliente

Quem usa: Squad 4. Pronto. Falta o Squad 1 incluir cartão, renegociação e a validade de 12 meses (`valida_ate`, já no banco).

`GET /api/v1/clientes/107/preferencias-ofertas` com `X-Cliente-ID: 107`

Resposta:

```json
{
  "data_referencia": "2027-07-01",
  "vigencia_resolucoes": {
    "bcb_602": "2027-03-31",
    "bcb_603": "2027-07-01",
    "em_vigor": true
  },
  "pendente_configuracao_inicial": false,
  "credito_no_pix_autorizado": false,
  "credito_no_pix_em_carencia": false,
  "credito_no_pix_liberado": false,
  "carencia_ate": null,
  "caminho_alteracao": "Menu → Preferências de Ofertas",
  "itens": [
    {
      "tipo_oferta": "CONSIGNADO",
      "nome": "Consignado",
      "norma_referencia": "BCB_602",
      "versao_termo": "TERMO_OFERTAS_602_V1",
      "finalidade": "Manifestação individual sobre o recebimento de ofertas de Empréstimo Consignado (Res. BCB nº 602).",
      "status_atual": "NAO_CONFIGURADA",
      "autorizada": false,
      "atualizado_em": null,
      "carencia_ate": null,
      "em_carencia": false,
      "evidencia_id": null
    },
    "..."
  ],
  "historico": [
    {
      "id_consentimento": 2,
      "evidencia_id": "00000000-0000-4000-8001-000000000107",
      "correlation_id": "CARGA-DE-TESTE",
      "id_cliente": 107,
      "tipo_oferta": "RENEGOCIACAO",
      "norma_referencia": "BCB_602",
      "acao": "AUTORIZADA",
      "carencia_ate": null,
      "valida_ate": "2028-04-01T09:41:00Z",
      "versao_termo": "TERMO_TESTE",
      "finalidade": "Carga dos clientes de teste.",
      "canal": "APP_BANESTES",
      "metodo_autenticacao": "CARGA_DE_TESTE",
      "ip_origem": "127.0.0.1",
      "user_agent": "carga",
      "ocorrido_em": "2027-04-02T09:41:00Z",
      "registrado_em": "2026-12-28T15:00:12.937257Z",
      "retencao_ate": "2032-04-02T09:41:00Z",
      "hash_sha256": "dc01a6914033ee58ac7e7d2e9014404574d3fd345062ad5d87a46e8394257f57",
      "nome": "Renegociacao"
    }
  ]
}
```


## Squad 2 · Avaliação do cliente

Quem usa: Squads 1 e 4. Resposta de exemplo. O Squad 2 troca pela regra real em `app/squads/s2_perfil/avaliacao.py`.

`GET /api/v1/capacidades/avaliacao/105` com `X-Cliente-ID: 105`

Resposta:

```json
{
  "exemplo": true,
  "id_cliente": 105,
  "avaliada_em": "2027-07-01T09:41:00Z",
  "versao_regra": "EXEMPLO",
  "vulneravel": true,
  "criterios": [
    {
      "codigo": "MINIMO_EXISTENCIAL",
      "artigo": "Res. BCB 602, art. 6º, I",
      "indica_vulnerabilidade": false
    },
    {
      "codigo": "IDADE_ESCOLARIDADE",
      "artigo": "Res. BCB 602, art. 6º, II",
      "indica_vulnerabilidade": false
    },
    {
      "codigo": "ROTATIVO_PERSISTENTE",
      "artigo": "Res. BCB 602, art. 6º, III",
      "indica_vulnerabilidade": false
    },
    {
      "codigo": "ATRASO_PERSISTENTE",
      "artigo": "Res. BCB 602, art. 6º, IV",
      "indica_vulnerabilidade": true
    }
  ],
  "adequacao": [
    {
      "tipo_oferta": "CONSIGNADO",
      "adequado": true
    },
    {
      "tipo_oferta": "EMPRESTIMO_CLT",
      "adequado": true
    },
    {
      "tipo_oferta": "CREDITO_PESSOAL",
      "adequado": true
    },
    {
      "tipo_oferta": "ANTECIPACAO_CREDITO",
      "adequado": true
    },
    {
      "tipo_oferta": "CREDITO_IMOBILIARIO",
      "adequado": true
    },
    {
      "tipo_oferta": "FINANCIAMENTO_VEICULOS_BENS",
      "adequado": true
    },
    {
      "tipo_oferta": "SAQUE_FGTS",
      "adequado": true
    },
    {
      "tipo_oferta": "CREDITO_NO_PIX",
      "adequado": true
    }
  ]
}
```


## Squad 3 · Simulação no Painel

Quem usa: Squads 2, 4, 5 e modalidades. Pronto. Guarde o `id_simulacao`: ele é exigido na contratação.

`POST /api/v1/capacidades/painel-dividas/110/simular` com `X-Cliente-ID: 110`

Envio:

```json
{
  "codigo_modalidade": "CREDITO_PESSOAL",
  "valor_solicitado": "2000.00",
  "quantidade_parcelas": 12
}
```

Resposta:

```json
{
  "id_simulacao": "fab48c55-1c1a-4a6a-8176-fc7339bc4aa7",
  "consumidor": "APP_PF_BANESTES",
  "simulacao": {
    "codigo_modalidade": "CREDITO_PESSOAL",
    "nome_modalidade": "Crédito Pessoal",
    "condicao_diferenciada": false,
    "valor_solicitado": "2000.00",
    "quantidade_parcelas": 12,
    "id_contrato_origem": null,
    "taxa_juros_mensal": "0.0390",
    "cet_anual_estimado_pct": "58.27",
    "valor_parcela": "211.87",
    "total_juros": "542.43",
    "valor_total_pagar": "2542.43",
    "desconto_direto_fgts": false,
    "fonte_pagamento": "RENDA",
    "painel_parcial": true,
    "fontes_nao_autorizadas": [
      "OPEN_FINANCE",
      "SCR"
    ],
    "percentual_nova_parcela_pct": "2.12",
    "comprometimento_atual_pct": "37.88",
    "comprometimento_projetado_pct": "40.00",
    "capacidade_mensal_residual": "6000.00",
    "parcela_maxima_segura": "210.87",
    "alerta_40_pct_projetado": true,
    "recomendacao": "ALERTA_RISCO"
  },
  "alertas_risco": [
    {
      "codigo": "ENDIVIDAMENTO_DESPROPORCIONAL",
      "artigo": "Res. BCB 601, Art. 7º, III",
      "severidade": "ALTA",
      "mensagem": "Há indícios de endividamento elevado ou parcelas em atraso na consolidação atual."
    },
    {
      "codigo": "COMPROMETIMENTO_40_PCT",
      "artigo": "Res. BCB 601, Art. 7º, IV",
      "severidade": "ALTA",
      "mensagem": "O comprometimento mensal projetado (40.00%) atinge ou supera o alerta de 40%."
    }
  ],
  "limite_alerta_pct": "40.00",
  "evolucao_futura": [
    {
      "competencia": "2027-08",
      "divida_sem_operacao": "37881.30",
      "divida_com_operacao": "40211.86",
      "comprometimento_sem_operacao_pct": "37.88",
      "comprometimento_com_operacao_pct": "40.00"
    },
    "..."
  ],
  "ciencia_formal_obrigatoria": true,
  "auditoria": {
    "evidencia_id": "fab48c55-1c1a-4a6a-8176-fc7339bc4aa7",
    "correlation_id": "bc9e324d-0807-4ccc-a2cd-a2aac4c4057a",
    "ocorrido_em": "2027-07-01T09:41:00Z",
    "retencao_ate": "2032-07-01T09:41:00Z",
    "politica_retencao": "BCB_5_ANOS_IMUTAVEL",
    "hash_sha256": "ee46b061ce15103d79ea2fbb1986a513a8822eda7de97b7a2f1daf9f10a82092"
  }
}
```


## Squad 4 · Decisão de oferta

Quem usa: App, e-mail e gerente. Resposta de exemplo. O Squad 4 troca pela regra real em `app/squads/s4_ofertas/decisao.py`.

`POST /api/v1/capacidades/ofertas/105/decidir` com `X-Cliente-ID: 105`

Envio:

```json
{
  "tipo_oferta": "CREDITO_PESSOAL",
  "iniciativa": "BANCO",
  "canal": "APP",
  "valor": "2000.00",
  "quantidade_parcelas": 12,
  "taxa_juros_mensal": "0.0390",
  "id_contrato_origem": null,
  "valor_dinheiro_novo": "2000.00"
}
```

Resposta:

```json
{
  "exemplo": true,
  "id_decisao": "f99b39fb-da6c-47af-bac4-01bc55421849",
  "id_cliente": 105,
  "tipo_oferta": "CREDITO_PESSOAL",
  "canal": "APP",
  "resultado": "SUPRIMIR",
  "motivo": "VULNERAVEL_SEM_AUTORIZACAO",
  "artigo": "Res. BCB 602, art. 5º, § 1º, I",
  "mensagem": "Atraso de 90 dias em outro banco, visto pelo SCR, e nenhuma autorização específica.",
  "versao_regra": "EXEMPLO",
  "decidida_em": "2027-07-01T09:41:00Z"
}
```


## Squad 5 · Devolução de Pix

Quem usa: Squad 3. Resposta de exemplo. O Squad 5 troca pela regra real em `app/squads/s5_contratos/pix_credito.py`.

`POST /api/v1/pix/devolucoes` com `X-Cliente-ID: 112`

Envio:

```json
{
  "codigo_e2e_pix": "00000000-0000-4000-8000-000000000112",
  "valor": "500.00",
  "motivo": "MED"
}
```

Resposta:

```json
{
  "exemplo": true,
  "id_emprestimo": 1112,
  "codigo_e2e_pix": "00000000-0000-4000-8000-000000000112",
  "motivo": "MED",
  "valor_devolvido": "500.00",
  "valor_abatido": "500.00",
  "valor_creditado_em_conta": "0.00",
  "saldo_devedor_antes": "600.00",
  "saldo_devedor_depois": "100.00",
  "devolvida_em": "2027-07-01T09:41:00Z"
}
```


## Clientes de teste e resultado esperado

| Cliente | Situação | Vulnerável | Decisão | Motivo |
| --- | --- | --- | --- | --- |
| 101 | Sem escolha | Não | Permitir | `SEM_IMPEDIMENTO` (Res. BCB 602, art. 4º) |
| 102 | Recusou a oferta | Não | Suprimir | `CLIENTE_NAO_AUTORIZOU` (Res. BCB 602, art. 4º) |
| 103 | Fora do perfil | Não | Suprimir | `FORA_DO_PERFIL` (Res. BCB 602, art. 8º, I) |
| 104 | Atraso de 89 dias | Não | Alertar | `DIVIDA_VENCIDA` (Res. BCB 601, art. 7º, III) |
| 105 | Atraso de 90 dias | Sim | Suprimir | `VULNERAVEL_SEM_AUTORIZACAO` (Res. BCB 602, art. 5º, § 1º, I) |
| 106 | Rotativo em 2 faturas | Não | Permitir | `SEM_IMPEDIMENTO` (Res. BCB 602, art. 6º, parágrafo único, I) |
| 107 | Renegociação autorizada | Sim | Permitir | `RENEGOCIACAO_VANTAJOSA` (Res. BCB 602, art. 5º, § 1º, II) |
| 108 | Renda insuficiente | Sim | Suprimir | `DINHEIRO_NOVO_PARA_VULNERAVEL` (Res. BCB 602, art. 5º, § 1º, II) |
| 109 | Renda em 39% | Não | Permitir | `SEM_IMPEDIMENTO` (Res. BCB 601, art. 7º, IV) |
| 110 | Renda em 40% | Não | Alertar | `COMPROMETIMENTO_40_PCT` (Res. BCB 601, art. 7º, IV) |
| 111 | Pix há 23 horas | Não | Suprimir | `CARENCIA_24H` (Res. BCB 603, art. 15-F) |
| 112 | Pix há 25 horas | Não | Permitir | `SEM_IMPEDIMENTO` (Res. BCB 603, art. 15-F) |
