# Correção da validação Colab — 27/12/2026

Relato: `CalledProcessError` na célula 1 ao executar `pip check`. Não foram enviados os nomes/versões dos pacotes em conflito, portanto a causa específica no runtime do usuário permanece não identificada. A correção trata o bloqueio indiferenciado do ambiente global, sem declarar que o conflito observado é necessariamente inofensivo.

Atualização do diagnóstico fornecido pelo usuário: IPython7.34.0 sem jedi; google-adk2.16.1 incompatível com opentelemetry-api1.46.2 e pydantic2.10.4; opentelemetry-sdk1.45.2 e semantic-conventions0.66b2 exigem API1.45.2; google-genai2.34.0 exige pydantic>=2.12.5; bigframes2.55.0 exige pillow>=13 enquanto o ambiente tem12.1.0. As versões compartilhadas pydantic2.10.4, API1.46.2 e pillow12.1.0 correspondem às constraints do projeto. O confronto local dos metadados confirma que nenhum dos consumidores que acusa conflito pertence à árvore de41 pacotes do simulador. Isso explica o bloqueio global, mas não demonstra que esses outros recursos do Colab funcionem normalmente; IPython faz parte da infraestrutura do notebook. A ausência anterior de diagnóstico acima descreve o primeiro relato, agora complementado. Não houve execução no Colab pelo agente.

No notebook gerado, a instalação continua obrigatória; o verificador mostra a saída completa do diagnóstico global e valida a árvore transitiva desde requirements.txt, suas versões e constraints, considerando marcadores/extras. Incompatibilidade ou ausência nessa árvore interrompe com detalhes. Diagnóstico com erro de execução também interrompe. Pacotes externos conflitantes continuam identificados com aviso explícito sobre possíveis efeitos em outros recursos do Colab. Servidor/thread, SQLite, assets inline, REST e Constituição preservados.

Verificações locais executadas:

- `python tools/check_colab_dependencies.py`: diagnóstico global íntegro e **41 pacotes** da aplicação compatíveis.
- Rechecagem final com `python -m pytest -q -p no:cacheprovider tests/test_colab_dependencies.py tests/test_chg28.py tests/test_chg17.py tests/test_acceptance_sdd.py -k "ColabDependencyCheck or ca80 or test_ca26_inline_colab_notebook or test_chg17_ca11_inline_docs_notebook_and_existing_schema" --junitxml=artifacts/colab-dependencies.xml`: **11 aprovados**, zero falhas/pulos/avisos. A execução inicial de nove casos teve dois avisos de cache sem permissão de escrita; o cache foi desabilitado na rechecagem.
- Casos controlados: conflito global externo visível; conflito real bloqueado; ausência transitiva; pin direto; constraint transitiva; diferentes consumidores do mesmo pacote; extras/marcadores/ciclos; falha do diagnóstico; notebook gerado determinístico/compilável.

A suíte integral anterior à correção registrou **276/276 aprovados** em artifacts/acceptance.xml, execução de 27/12. Não foi reexecutada integralmente para esta alteração restrita à preparação Colab. O reflog local registra push de `02d7437` na rodada do usuário; `git ls-remote origin refs/heads/main` confirmou `02d74374aea7c638dc4a4d30f9b40a8420d8c1f7` nesta rodada. Esta correção ainda requer sua própria publicação e nova execução no Colab; testes locais não equivalem a validação do runtime remoto.

Referências técnicas: [pip check](https://pip.pypa.io/en/stable/cli/pip_check/) e [Requirement / marcadores e extras](https://packaging.pypa.io/en/stable/requirements.html).

Tentativa de publicação desta correção: `git add -- sdd/...` falhou com `Unable to create .git/index.lock: Permission denied` no perfil desta sessão. Nenhum commit novo ou push da correção. `tools/publish.ps1` inclui o novo verificador no grupo Colab e permite continuar pelo PowerShell do usuário, mantendo documentos separados do código e todos os gates.
