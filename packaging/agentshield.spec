# PyInstaller spec for the standalone AgentShield app.
#   pip install . pyinstaller
#   pyinstaller packaging/agentshield.spec --noconfirm
# Output: dist/AgentShield(.exe)
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent
UI = ROOT / "agentshield" / "ui"
ICON = UI / "assets" / "agentshield.ico"

hidden = (
    collect_submodules("uvicorn")
    + collect_submodules("agentshield")
    + ["psutil"]
)

a = Analysis(
    [str(ROOT / "packaging" / "launcher.py")],
    pathex=[str(ROOT)],
    datas=[(str(UI), "agentshield/ui")],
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
    name="AgentShield",
    icon=str(ICON) if sys.platform != "darwin" else None,
    console=True,          # the window shows the gateway URLs; closing it stops AgentShield
    upx=False,
    strip=False,
)
