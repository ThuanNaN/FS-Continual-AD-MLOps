param(
    [string]$Source = "demo",
    [int]$Limit = 64,
    [string]$PushTo = ""
)

$ErrorActionPreference = "Stop"

function Invoke-Step {
    $command, $arguments = $args
    $arguments = @($arguments)
    & $command @arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed ($LASTEXITCODE): $args"
    }
}

if (!(Test-Path .git)) { Invoke-Step git init }
if (!(Test-Path .dvc)) { Invoke-Step dvc init }
if (!(Test-Path raw)) { Invoke-Step python prepare.py $Source --limit $Limit }

Invoke-Step dvc add raw
Invoke-Step dvc repro
Invoke-Step dvc metrics show

if ($PushTo) {
    Invoke-Step dvc push -r $PushTo
}
