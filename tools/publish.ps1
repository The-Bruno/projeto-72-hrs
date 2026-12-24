param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)

function Invoke-Git {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$GitArgs)
    & git @GitArgs
    if ($LASTEXITCODE -ne 0) { throw "Git falhou: $GitArgs" }
}

function Commit-Group {
    param([string]$Message,[string[]]$Paths)
    Invoke-Git add -- @Paths
    $staged = & git diff --cached --name-only
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao revisar arquivos staged.' }
    foreach ($file in $staged) {
        if ($file -match '(^material-apoio/|(^|/)AGENTS\.md$|\.(db|sqlite|sqlite3)(-|$)|^artifacts/|^\.runtime/)') {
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
& $testPython -m pip install -r requirements-test.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependencias nao instaladas; push interrompido.' }
& $testPython tools/fetch_vendor.py
if ($LASTEXITCODE -ne 0) { throw 'Chart.js indisponivel; push interrompido.' }
& $testPython -m playwright install chromium
if ($LASTEXITCODE -ne 0) { throw 'Chromium indisponivel; push interrompido.' }
& $testPython -m pytest -q --junitxml=artifacts/acceptance.xml
if ($LASTEXITCODE -ne 0) { throw 'Testes falharam; push interrompido.' }
[xml]$results = Get-Content -LiteralPath artifacts/acceptance.xml -Raw
if ($results.SelectNodes('//testcase/skipped').Count -gt 0) { throw 'Testes pulados; push interrompido.' }
& git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw 'Staging preexistente: revise antes de criar commits atomicos.' }
Commit-Group 'docs(sdd): registre especificacao e aprovacao' @('.gitignore','sdd','especificacao-apresentacao-bcb-601-602-603.md','fundamentacao-regulatoria-e-qa-banca.md','stack-e-metodologias-apresentacao.md','matriz-evidencias-areas.csv','modelo-ata-evidencia-areas.md','mockup-app-raio-x-api.jpg')
Commit-Group 'feat(db): persista cenarios ficticios e evidencias' @('app/__init__.py','app/finance.py','app/storage','app/audit.py')
Commit-Group 'feat(api): consolide dividas e avalie credito' @('app/domain.py','app/core.py','app/models.py','app/main.py','app/capabilities','app/engine','requirements.txt')
Commit-Group 'feat(ui): conecte os apps ao raio x da API' @('app/static','tools/fetch_vendor.py')
Commit-Group 'feat(colab): prepare execucao no novo repositorio' @('colab','tools/build_notebook.py','README.md')
Commit-Group 'test(sdd): cubra criterios e registre validacao' @('tests','pytest.ini','requirements-test.txt','.github','tools/preview_fixture.py','tools/inspect_static.cjs','tools/validate_runtime.py','tools/publish.ps1','validation')
Invoke-Git diff --check
if (& git status --porcelain --untracked-files=no) { throw 'Arquivos rastreados mudaram durante a publicacao.' }
Invoke-Git push -u origin main
