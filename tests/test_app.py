"""Regression tests for AppController wiring."""

from __future__ import annotations

from unittest import mock

from pisca_foto import app


def test_build_icon_can_read_enabled_during_init(tmp_path):
    """build_icon queries controller.is_enabled() while __init__ runs, so
    _enabled must exist before the icon is built (regression: crashed the .exe
    with AttributeError: 'AppController' object has no attribute '_enabled')."""

    def build_icon_spy(controller):
        # Mirror tray.build_icon, which calls is_enabled() during construction.
        controller.is_enabled()
        return mock.MagicMock()

    with mock.patch.object(app, "tk") as tk_mod, mock.patch.object(
        app, "build_icon", side_effect=build_icon_spy
    ):
        tk_mod.Tk.return_value = mock.MagicMock()
        controller = app.AppController(tmp_path)

    assert controller.is_enabled() is True  # iniciar_ativo defaults to true
