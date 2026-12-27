param([switch]$Push)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$pythonPath=Join-Path (Get-Location) '.venv/Scripts/python.exe'
& $pythonPath -m pytest -q --junitxml=artifacts/chg30/acceptance.xml
if($LASTEXITCODE -ne 0){throw 'Testes falharam; publicacao interrompida.'}
[xml]$results=Get-Content -LiteralPath artifacts/chg30/acceptance.xml -Raw
if($results.SelectNodes('//testcase/skipped').Count){throw 'Ha testes pulados.'}
git diff --check
if($LASTEXITCODE -ne 0){throw 'Diff invalido.'}
$tracked=git ls-files
if($tracked -match '(^material-apoio/|(^|/)AGENTS\.md$|^artifacts/|^runtime/|^output/|\.(db|sqlite|sqlite3)$)'){throw 'Arquivo privado ou gerado rastreado.'}
if($Push){
    if(git status --porcelain --untracked-files=no){throw 'Crie os commits atomicos antes do push.'}
    git push origin main
    if($LASTEXITCODE -ne 0){throw 'Push falhou.'}
}else{Write-Output 'Validacao concluida. Nenhum commit ou push automatico.'}
