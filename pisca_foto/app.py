"""Wire config, pool, scheduler, flasher, and tray into a running app."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path

from . import autostart
from .config import load_config
from .flasher import Flasher
from .image_pool import ImagePool
from .scheduler import FlashScheduler
from .tray import build_icon, _make_image

log = logging.getLogger("pisca_foto")


def _base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path.cwd()


def _autostart_command(base: Path) -> str:
    if getattr(sys, "frozen", False):
        return f'"{Path(sys.executable).resolve()}"'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    return f'"{pythonw}" -m pisca_foto'


class AppController:
    def __init__(self, base_dir: Path):
        self._base = base_dir
        self._config_path = base_dir / "config.ini"
        self._config = load_config(self._config_path)

        self._root = tk.Tk()
        self._root.withdraw()

        self._pool = ImagePool(base_dir / self._config.pasta_imagens)
        self._flasher = Flasher(self._root, self._get_config)
        self._scheduler = FlashScheduler(
            self._get_config,
            self._root.after,
            self._root.after_cancel,
            self._do_flash,
        )
        self._enabled = self._config.iniciar_ativo
        self._icon = build_icon(self)

    # --- provider used by flasher and scheduler ---
    def _get_config(self):
        return self._config

    def _do_flash(self) -> None:
        path = self._pool.pick()
        if path is None:
            log.info("app: nenhuma imagem na pasta, nada a piscar")
            return
        self._flasher.flash(path)

    # --- controller API used by the tray ---
    def is_enabled(self) -> bool:
        return self._enabled

    def toggle(self) -> None:
        self._root.after_idle(self._apply_toggle)

    def _apply_toggle(self) -> None:
        self._enabled = not self._enabled
        if self._enabled:
            self._scheduler.start()
        else:
            self._scheduler.stop()
        self._icon.icon = _make_image(self._enabled)
        self._icon.update_menu()

    def flash_now(self) -> None:
        self._root.after_idle(self._scheduler.trigger_now)

    def open_folder(self) -> None:
        folder = self._base / self._config.pasta_imagens
        folder.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(folder)  # type: ignore[attr-defined]  # Windows
        except AttributeError:
            subprocess.Popen(["xdg-open", str(folder)])  # dev fallback

    def reload(self) -> None:
        self._root.after_idle(self._apply_reload)

    def _apply_reload(self) -> None:
        self._config = load_config(self._config_path)
        self._pool = ImagePool(self._base / self._config.pasta_imagens)
        log.info("app: config e imagens recarregadas")

    def is_autostart(self) -> bool:
        return autostart.is_enabled(autostart.startup_dir())

    def toggle_autostart(self) -> None:
        startup = autostart.startup_dir()
        if autostart.is_enabled(startup):
            autostart.disable(startup)
        else:
            autostart.enable(_autostart_command(self._base), startup)
        self._icon.update_menu()

    def quit(self) -> None:
        self._icon.stop()
        self._root.after_idle(self._root.destroy)

    # --- lifecycle ---
    def start(self) -> None:
        if self._enabled:
            self._scheduler.start()
        threading.Thread(target=self._icon.run, daemon=True).start()
        self._root.mainloop()


def run() -> None:
    base = _base_dir()
    logging.basicConfig(
        filename=str(base / "pisca-foto.log"),
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    log.info("app: iniciando em %s", base)
    AppController(base).start()
