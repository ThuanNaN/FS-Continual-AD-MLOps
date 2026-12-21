param([string]$Source = "demo", [string]$PushTo = "")
$ErrorActionPreference = "Stop"
function Invoke-LabStep {
    $command, $arguments = $args
    $arguments = @($arguments)
    & $command @arguments
    if ($LASTEXITCODE -ne 0) { throw "Failed $args" }
}
if (!(Test-Path .git)) { Invoke-LabStep git init }
if (!(Test-Path .dvc)) { Invoke-LabStep dvc init }
if (!(Test-Path raw)) { Invoke-LabStep python prepare.py $Source }
Invoke-LabStep dvc add raw
Invoke-LabStep dvc repro
Invoke-LabStep dvc metrics show
if ($PushTo) { Invoke-LabStep dvc push -r $PushTo }
