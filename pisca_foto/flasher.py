"""Display a single image full-screen for a short 'flash'."""

from __future__ import annotations

import logging
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageTk

log = logging.getLogger("pisca_foto")


class Flasher:
    def __init__(self, root: tk.Tk, config_provider):
        self._root = root
        self._config_provider = config_provider

    def flash(self, image_path: Path) -> None:
        cfg = self._config_provider()
        try:
            image = Image.open(image_path)
            image.load()
        except Exception as exc:  # noqa: BLE001 - never crash on a bad image
            log.warning("flasher: falha ao abrir %s (%s), pulando", image_path, exc)
            return

        sw = self._root.winfo_screenwidth()
        sh = self._root.winfo_screenheight()
        prepared = self._prepare(image, sw, sh, cfg.ajuste)

        top = tk.Toplevel(self._root)
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        top.geometry(f"{sw}x{sh}+0+0")
        top.configure(bg="black")

        photo = ImageTk.PhotoImage(prepared)
        label = tk.Label(top, image=photo, bg="black", borderwidth=0, highlightthickness=0)
        label.image = photo  # keep a reference alive
        label.place(relx=0.5, rely=0.5, anchor="center")

        top.after(max(1, cfg.duracao_flash_ms), top.destroy)

    @staticmethod
    def _prepare(image: Image.Image, sw: int, sh: int, ajuste: str) -> Image.Image:
        image = image.convert("RGBA")
        if ajuste == "stretch":
            return image.resize((sw, sh))
        if ajuste == "center":
            return image
        # fit: preserve aspect ratio within the screen
        ratio = min(sw / image.width, sh / image.height)
        new_size = (max(1, int(image.width * ratio)), max(1, int(image.height * ratio)))
        return image.resize(new_size)
