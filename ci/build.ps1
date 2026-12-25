# The build TeamCity runs for every branch: compile, test, then a check of the real command.
$ErrorActionPreference = 'Stop'
function Step($name, $expected, [scriptblock]$cmd) {
    Write-Output "== $name"
    & $cmd
    if ($LASTEXITCODE -ne $expected) { Write-Output "FAILED: $name (exit $LASTEXITCODE, expected $expected)"; exit 1 }
}
Set-Location (Split-Path $PSScriptRoot)
Step 'compile' 0 { py -3.13 -m compileall -q budget_guard tests }
Step 'tests' 0 { cmd /c "py -3.13 -m unittest discover -s tests -v 2>&1" }
Step 'example (one run is over budget, so exit 1 is correct)' 1 { py -3.13 -m budget_guard --prices examples/prices.json --budget 5.00 examples/usage.jsonl }
Write-Output 'BUILD PASSED'
