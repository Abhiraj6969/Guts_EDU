param([switch]$Tutor)
$testDir=(New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("guts-v6-"+[guid]::NewGuid()))).FullName
$env:GUTS_DATA_DIR=$testDir
$env:QT_QPA_PLATFORM="offscreen"
$env:PYTHONPATH="$testDir;$(Get-Location)"
$env:GUTS_TEST_RESULT=(Join-Path (Get-Location) "docs\test-runs\v6-launcher.json")
$launcher='.\GUTS EDU.exe'
if ($Tutor) {
    $launcher='.\GUTS EDU Tutor.exe'
    $env:GUTS_TEST_RESULT=Join-Path (Get-Location) "docs\test-runs\ml-launcher.json"
}
@'
import json,os
from pathlib import Path
from PySide6.QtCore import QTimer
from ui.classroom_v6 import Classroom
show = Classroom.show
def inspect(w):
    show(w)
    def check():
        Path(os.environ["GUTS_TEST_RESULT"]).write_text(json.dumps(dict(cwd=Path.cwd().name,visible=w.isVisible(),phase=w.phase,microphone=w.recording,ready=w.create.isEnabled())))
        w.close()
    QTimer.singleShot(350,check)
Classroom.show=inspect
'@ | Set-Content -LiteralPath (Join-Path $testDir sitecustomize.py) -Encoding UTF8
$p=Start-Process -FilePath (Resolve-Path $launcher).Path -WorkingDirectory $testDir -WindowStyle Hidden -PassThru
if ($p.WaitForExit(40000)) {Write-Output "Exit $($p.ExitCode)"} else {Write-Output "pending $($p.Id)"}
Get-Content $env:GUTS_TEST_RESULT
