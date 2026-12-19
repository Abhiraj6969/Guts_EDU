"""Incremental UI build using the same dependency analysis as GUTS_EDU.spec."""
import ast
from pathlib import Path
root = Path(SPECPATH).parent
cache = root / 'build' / 'GUTS_EDU' / 'Analysis-00.toc'
analysis = ast.literal_eval(cache.read_text(encoding="utf8"))
scripts, pure, binaries, datas = (analysis[i] for i in (13, 14, 15, 18))
assert Path(scripts[-1][1]).resolve() == root / 'main.py'
modules = {entry[0] for entry in pure}
assert {'ui.classroom_v6','ui.studio','app.providers.nvidia'} <= modules
if 'ui.paper' not in modules:
    pure.append(('ui.paper',str(root/'ui'/'paper.py'),'PYMODULE'))
if 'ui.slide_lesson' not in modules:
    pure.append(('ui.slide_lesson',str(root/'ui'/'slide_lesson.py'),'PYMODULE'))
pyz = PYZ(pure)
exe = EXE(pyz, scripts, binaries, datas, [], name='GUTS_EDU', debug=False,
          bootloader_ignore_signals=False, strip=False, upx=True, console=False,
          disable_windowed_traceback=False)
