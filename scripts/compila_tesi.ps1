$ErrorActionPreference = 'Stop'
$taskThesisRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $taskThesisRoot
try {
    $taskLatexSteps = @(
        @{ Program = 'pdflatex'; Args = @('-interaction=batchmode', '-halt-on-error', 'main.tex') },
        @{ Program = 'bibtex'; Args = @('main') },
        @{ Program = 'pdflatex'; Args = @('-interaction=batchmode', '-halt-on-error', 'main.tex') },
        @{ Program = 'pdflatex'; Args = @('-interaction=batchmode', '-halt-on-error', 'main.tex') }
    )
    foreach ($taskStep in $taskLatexSteps) {
        $taskLatexArgs = $taskStep.Args
        & $taskStep.Program @taskLatexArgs
        if ($LASTEXITCODE -ne 0) {
            Get-Content -LiteralPath 'main.log' -Tail 35
            throw "Compilazione fallita: $($taskStep.Program)"
        }
    }
    Write-Output 'PDF compilato: main.pdf'
} finally {
    Pop-Location
}
