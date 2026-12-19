$ErrorActionPreference="Stop"
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    & .\.venv\Scripts\python.exe -m PyInstaller --onedir --windowed --name "GUTS Tutor" --specpath build --workpath build\tutor-work --distpath dist --collect-data piper_tts --collect-data faster_whisper --add-data "$((Resolve-Path data\voices).Path)\*.onnx*:bundled_voices" tutor_desktop.py
    if ($LASTEXITCODE -ne 0) {throw 'Tutor build failed.'}
    $bytes=(Get-ChildItem -Recurse -File -LiteralPath 'dist\GUTS Tutor' | Measure-Object -Sum Length).Sum
    if ($bytes -gt 20000000000) {throw 'Exceeded the 20 GB budget.'}
    Write-Output "Tutor package $bytes bytes"
} finally { Pop-Location }
