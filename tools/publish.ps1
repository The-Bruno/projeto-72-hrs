param([string]$Python = 'python', [switch]$SkipDependencyInstall)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)

function Invoke-Git {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$GitArgs)
    & git @GitArgs
    if ($LASTEXITCODE -ne 0) { throw "Git falhou: $GitArgs" }
}

function Commit-Group {
    param([string]$Message,[string[]]$Paths)
    $existing = @($Paths | Where-Object { Test-Path -LiteralPath $_ })
    if (-not $existing.Count) { return }
    Invoke-Git add -- @existing
    $staged = & git diff --cached --name-only
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao revisar arquivos staged.' }
    foreach ($file in $staged) {
        if ($file -match '(^material-apoio/|(^|/)AGENTS\.md$|\.(db|sqlite|sqlite3)(-|$)|^artifacts/|^\.runtime/|^runtime/|^output/|^\.agents/|^\.venv/|(^|/)\.env($|\.)|\.(pem|key)$)') {
            throw "Arquivo privado/gerado no staging: $file"
        }
    }
    & git diff --cached --quiet
    if ($LASTEXITCODE -eq 1) { Invoke-Git commit -m $Message }
    elseif ($LASTEXITCODE -ne 0) { throw 'Falha ao inspecionar diff staged.' }
}

if (-not (Test-Path -LiteralPath '.git')) { Invoke-Git init -b main }
$branch = & git branch --show-current
if ($branch -ne 'main') { throw 'Execute na branch main; nenhuma branch foi alterada automaticamente.' }
foreach ($privatePath in @('AGENTS.md','material-apoio/0 - login-v2.jpg')) {
    & git check-ignore --quiet -- $privatePath
    if ($LASTEXITCODE -ne 0) { throw "Ignore de privacidade ausente: $privatePath" }
}
$remote = & git remote get-url origin 2>$null
if ($LASTEXITCODE -ne 0) { Invoke-Git remote add origin 'https://github.com/jorgyan-lab/desafio-72-hrs-v2.git' }
elseif ($remote -ne 'https://github.com/jorgyan-lab/desafio-72-hrs-v2.git') { throw 'Origin aponta para outro repositorio. Revise antes de publicar.' }

if (-not (Test-Path -LiteralPath '.venv/Scripts/python.exe')) {
    & $Python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Nao foi possivel preparar o Python local.' }
}
$testPython = Join-Path (Get-Location) '.venv/Scripts/python.exe'
if (-not $SkipDependencyInstall) {
    & $testPython -m pip install -r requirements-test.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependencias nao instaladas; push interrompido.' }
}
& $testPython -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependencias inconsistentes; push interrompido.' }
& $testPython tools/fetch_vendor.py
if ($LASTEXITCODE -ne 0) { throw 'Chart.js indisponivel; push interrompido.' }
if (-not $SkipDependencyInstall) {
    & $testPython -m playwright install chromium
    if ($LASTEXITCODE -ne 0) { throw 'Chromium indisponivel; push interrompido.' }
}
& $testPython tools/build_notebook.py
if ($LASTEXITCODE -ne 0) { throw 'Notebook nao gerado; push interrompido.' }
& $testPython -m pytest -q --junitxml=artifacts/acceptance.xml
if ($LASTEXITCODE -ne 0) { throw 'Testes falharam; push interrompido.' }
[xml]$results = Get-Content -LiteralPath artifacts/acceptance.xml -Raw
if ($results.SelectNodes('//testcase/skipped').Count -gt 0) { throw 'Testes pulados; push interrompido.' }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw 'Staging preexistente: revise antes de criar commits atomicos.' }
Invoke-Git fetch origin
& git show-ref --verify --quiet refs/remotes/origin/main
if ($LASTEXITCODE -eq 0) {
    & git merge-base --is-ancestor origin/main HEAD
    if ($LASTEXITCODE -ne 0) { throw 'Main remoto divergiu ou avancou; integre as alteracoes antes de publicar. Nenhum push forcado sera feito.' }
}
# Movimentos de modulos e assets sao inseparaveis: nao fabricar commits historicos
# nem deixar a fabrica apontando para arquivos inexistentes entre commits.
Commit-Group 'docs(sdd): registre evolucoes aprovadas e auditoria obrigatoria' @('sdd')
Commit-Group 'feat(api): integre servicos e evidencias regulatorias' @('app','requirements.txt','constraints.txt')
Commit-Group 'feat(colab): atualize carga segura do simulador' @('colab','tools/build_notebook.py','tools/fetch_vendor.py','tools/check_colab_dependencies.py')
Commit-Group 'test(sdd): valide jornadas e preserve contratos historicos' @('tests','pytest.ini','requirements-test.txt','tools/preview_fixture.py','tools/inspect_static.cjs','tools/validate_runtime.py')
Commit-Group 'docs(demo): registre validacao e instrucao de publicacao' @('README.md','docs','validation','tools/publish.ps1','.gitignore')
Invoke-Git diff --check
if (& git status --porcelain --untracked-files=no) { throw 'Arquivos rastreados mudaram durante a publicacao.' }
Invoke-Git push -u origin main
$localSha = & git rev-parse HEAD
if ($LASTEXITCODE -ne 0) { throw 'Nao foi possivel ler o SHA local.' }
$remoteRef = & git ls-remote origin refs/heads/main
if ($LASTEXITCODE -ne 0 -or -not $remoteRef -or (($remoteRef -split '\s+')[0] -ne $localSha)) {
    throw 'Push nao confirmado pelo SHA remoto; verifique a rede e o repositorio.'
}
Write-Host "Publicado e confirmado: $localSha"
Write-Host 'Colab: https://colab.research.google.com/github/jorgyan-lab/desafio-72-hrs-v2/blob/main/colab/simulador_banestes.ipynb'
