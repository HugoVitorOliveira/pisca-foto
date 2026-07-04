"""Enable/disable launching pisca-foto when Windows starts.

Uses a .bat file placed in the user's Startup folder (dependency-free).
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

log = logging.getLogger("pisca_foto")

SHORTCUT_NAME = "pisca-foto.bat"


def startup_dir() -> Path:
    appdata = os.environ.get("APPDATA", "")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def is_enabled(startup: Path, name: str = SHORTCUT_NAME) -> bool:
    return (Path(startup) / name).exists()


def enable(command: str, startup: Path, name: str = SHORTCUT_NAME) -> None:
    startup = Path(startup)
    startup.mkdir(parents=True, exist_ok=True)
    launcher = startup / name
    launcher.write_text(f'@echo off\r\nstart "" {command}\r\n', encoding="utf-8")
    log.info("autostart: habilitado em %s", launcher)


def disable(startup: Path, name: str = SHORTCUT_NAME) -> None:
    launcher = Path(startup) / name
    try:
        launcher.unlink()
        log.info("autostart: desabilitado")
    except FileNotFoundError:
        pass
