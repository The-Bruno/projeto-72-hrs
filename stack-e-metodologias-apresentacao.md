# Stack Tecnológica, Plataformas e Metodologias — Material para Apresentação

> Resumo estruturado e pronto para slides listando **tecnologias, plataformas, linguagens, frameworks, padrões arquiteturais e metodologias** adotados na construção do simulador das **Resoluções BCB nº 601, 602 e 603**.

---

## 1. Plataformas e Infraestrutura

| Plataforma | Papel no Projeto |
| :--- | :--- |
| **Google Colab** | Ambiente de execução e hospedagem do backend, banco de dados e interface interativa da demonstração (`serve_kernel_port_as_window` / túnel opcional `cloudflared`). |
| **Google Drive** | Persistência opcional do arquivo de banco de dados SQLite (`.db`) e armazenamento das provas documentais de evidências com as áreas. |
| **Google Sheets** | Gestão da Matriz Central de Evidências de conversas com as áreas (`Evidencias_Areas`), simuladores auxiliares e exportação opcional de logs. |
| **Google Docs** | Documentação formal de políticas regulatórias, contratos de APIs entre squads e Dossiê/Atas de Evidências validadas pelas áreas. |
| **GitHub** | Repositório remoto de versionamento (`desafio-72-hrs-banestes`) para rastreabilidade de código e artefatos SDD. |

---

## 2. Linguagens e Frameworks

| Categoria | Tecnologia | Uso no Projeto |
| :--- | :--- | :--- |
| **Backend (Linguagem)** | **Python 3** | Lógica das APIs internas, APIs externas simuladas, regras de consentimento, cálculo de comprometimento de renda e auditoria de 5 anos. |
| **Framework de API** | **FastAPI** + **Uvicorn** | Servidor HTTP assíncrono, rotas REST versionadas (`/api/v1/...`), servidor de frontend estático e documentação interativa automática (**Swagger / OpenAPI 3.0**). |
| **Validação de Contratos** | **Pydantic** | Tipagem forte e validação estrita de payloads JSON (Request/Response) garantindo contratos claros para os demais squads. |
| **Frontend (Interface)** | **HTML5, CSS3 e JavaScript (Vanilla ES6+)** | Reprodução fiel das telas do aplicativo **Banestes**, Segundo App Bancário (Instituição Externa), **Painel Raio-X da API** e **Fluxograma em blocos em tempo real**. |
| **Visualização de Dados** | **Chart.js / SVG** | Gráficos de evolução temporal e composição consolidada de dívidas no **Painel de Dívidas (Res. 601)** + fluxograma interativo em blocos. |
| **Banco de Dados & SQL** | **SQLite (`sqlite3`)** | Persistência relacional embarcada no Colab: contas fictícias, consentimentos 602/603, transações Pix, empréstimos internos/externos, parcelas e trilha de auditoria imutável de 5 anos. |
| **Formato de Dados** | **JSON** e **CSV** | Troca de dados nas APIs REST (exibidos ao vivo no Raio-X) e importação/exportação da matriz de evidências. |

---

## 3. Padrões de Arquitetura, Integração e Compliance

- **Arquitetura RESTful Versionada (`/api/v1/...`):** separação clara entre **APIs Internas** (core do banco) e **APIs Externas Simuladas** (**Open Finance**, **SCR Bacen** e **Instituição Externa / Banco B**).
- **OpenAPI 3.0 (Swagger):** contratos de API gerados automaticamente (`/openapi.json`) para interoperabilidade com os demais squads.
- **Padrão *Adapter / Mapper*:** camada de tradução de payloads na borda da API para conversar com os contratos dos demais squads sem acoplar interface ou banco de dados.
- **Envelope JSON Padronizado + `Correlation-ID`:** rastreabilidade ponta a ponta entre interface, API interna, APIs externas e auditoria.
- **Trilha de Auditoria Imutável (*Append-Only*) com Guarda de 5 Anos:** uma tabela por assunto (`consentimentos_ofertas`, `evidencias_painel_dividas`, `decisoes_oferta` e outras) com `evidencia_id` (UUID), `timestamp_utc` (ISO-8601), `retencao_ate (+5 anos)` e integridade criptográfica via **Hash SHA-256** (`hashlib`).
- **Observabilidade ao Vivo (*API X-Ray* + Fluxograma Dinâmico):** visualização em tempo real do tráfego HTTP/JSON e do caminho entre APIs internas e externas durante a apresentação.
- **Privacidade por Design (*Privacy by Design*):** 100% de dados fictícios na aplicação e bloqueio estrito de arquivos sensíveis via `.gitignore`.

---

## 4. Metodologias e Práticas de Engenharia

| Metodologia / Prática | Como é Aplicada no Projeto |
| :--- | :--- |
| **SDD (*Spec-Driven Development*)** | Desenvolvimento guiado por artefatos estruturados (`Constitution → Spec → Plan → Contracts → Tasks`) como Fonte Única da Verdade antes do código. |
| **BDD (*Behavior-Driven Development*)** | Critérios de aceite escritos no formato **`Dado / Quando / Então`** (`CA-01` a `CA-05`) em `sdd/02-spec.md`. |
| **Git Flow Simplificado + Angular Conventional Commits** | Versionamento atômico por fase/tarefa usando o padrão `<tipo>(<escopo>): <descrição>` (`docs`, `feat`, `fix`, `refactor`, `test`, `chore`). |
| **Governança Orientada a Evidências** | Rastreabilidade formal de todas as conversas com as áreas (Compliance, Risco, Produtos, CRM, TI/Open Finance e UX) via Matriz de Evidências + Dossiê de Atas com "De acordo". |
| **Diagramação como Código (*Docs as Code*)** | Especificações, contratos e diagramas arquiteturais (**Mermaid**) versionados em Markdown junto ao código no GitHub. |

---

## 5. Resumo Enxuto para 1 Slide (Bullet Points)

- **Plataformas:** Google Colab • Google Sheets • Google Docs • Google Drive • GitHub
- **Linguagens & Frameworks:** Python 3 • FastAPI • Pydantic • SQL (SQLite) • HTML5 / CSS3 / JS • JSON • Chart.js / SVG
- **Arquitetura & Compliance:** REST `/api/v1` • OpenAPI 3.0 • Open Finance & SCR (simulados) • `Correlation-ID` • Auditoria *Append-Only* 5 anos (SHA-256) • *Adapter* entre Squads
- **Metodologias:** **SDD** (*Spec-Driven Development*) • **BDD** (`Dado/Quando/Então`) • **Git + Angular Conventional Commits** • **Docs as Code** • Governança por Evidências
