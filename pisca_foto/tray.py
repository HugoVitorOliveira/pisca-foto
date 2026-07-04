"""System-tray icon and menu for pisca-foto."""

from __future__ import annotations

import pystray
from PIL import Image, ImageDraw


def _make_image(enabled: bool) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    color = (60, 200, 90, 255) if enabled else (140, 140, 140, 255)
    draw.ellipse((10, 10, 54, 54), fill=color)
    return img


def build_icon(controller) -> pystray.Icon:
    def status_text(_item):
        return "● Rodando (ON)" if controller.is_enabled() else "○ Pausado (OFF)"

    menu = pystray.Menu(
        pystray.MenuItem(status_text, None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(
            lambda _i: "Pausar" if controller.is_enabled() else "Ativar",
            lambda icon, _item: controller.toggle(),
        ),
        pystray.MenuItem("Piscar agora", lambda icon, _item: controller.flash_now()),
        pystray.MenuItem("Abrir pasta de imagens", lambda icon, _item: controller.open_folder()),
        pystray.MenuItem("Recarregar imagens e config", lambda icon, _item: controller.reload()),
        pystray.MenuItem(
            "Iniciar com o Windows",
            lambda icon, _item: controller.toggle_autostart(),
            checked=lambda _item: controller.is_autostart(),
        ),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Sair", lambda icon, _item: controller.quit()),
    )

    icon = pystray.Icon(
        "pisca-foto",
        icon=_make_image(controller.is_enabled()),
        title="pisca-foto",
        menu=menu,
    )
    return icon
