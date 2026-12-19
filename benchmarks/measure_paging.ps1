param(
    [Parameter(Mandatory)][ValidateSet("benchmarks.residency","benchmarks.lease_probe")][string]$Module,
    [Parameter(Mandatory)][string]$Output,
    [Parameter(Mandatory)][int]$Pairs
)
$pagingPath = [IO.Path]::GetFullPath("$Output.paging.jsonl")
if ((Test-Path -LiteralPath $Output) -or (Test-Path -LiteralPath $pagingPath)) {
    throw "Choose a new output path."
}
$monitor = Start-Job -ArgumentList $pagingPath -ScriptBlock {
    param($destination)
    $counters = '\Memory\Pages Input/sec','\Memory\Pages Output/sec','\Memory\Available MBytes','\Processor(_Total)\% Processor Time'
    Get-Counter $counters -SampleInterval 2 -MaxSamples 900 | ForEach-Object {
        $sample = [ordered]@{utc=$_.Timestamp.ToUniversalTime().ToString('o')}
        foreach ($value in $_.CounterSamples) {
            $sample[$value.Path.Split('\')[-1]] = $value.CookedValue
        }
        ($sample | ConvertTo-Json -Compress) | Add-Content -Encoding UTF8 -LiteralPath $destination
    }
}
try {
    & .\.venv\Scripts\python -m $Module $Output --pairs $Pairs
    $benchmarkExit = $LASTEXITCODE
} finally {
    Stop-Job $monitor
    Receive-Job $monitor
    Remove-Job $monitor
}
exit $benchmarkExit
