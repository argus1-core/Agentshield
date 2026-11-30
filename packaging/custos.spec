# PyInstaller spec for the standalone Custos app.
#   pip install . pyinstaller
#   pyinstaller packaging/custos.spec --noconfirm
# Output: dist/Custos(.exe)
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent
UI = ROOT / "custos" / "ui"
ICON = UI / "assets" / "custos.ico"

hidden = (
    collect_submodules("uvicorn")
    + collect_submodules("custos")
    + ["psutil"]
)

a = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT)],
    datas=[(str(UI), "custos/ui")],
    hiddenimports=hidden,
    excludes=["tkinter", "matplotlib", "numpy", "pandas", "PIL", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Custos",
    icon=str(ICON) if sys.platform != "darwin" else None,
    console=True,          # the window shows the gateway URLs; closing it stops Custos
    upx=False,
    strip=False,
)
