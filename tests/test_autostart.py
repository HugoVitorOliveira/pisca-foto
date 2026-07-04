from pisca_foto import autostart


def test_disabled_by_default(tmp_path):
    assert autostart.is_enabled(tmp_path) is False


def test_enable_creates_launcher_with_command(tmp_path):
    autostart.enable(r"C:\apps\pisca-foto.exe", tmp_path)
    assert autostart.is_enabled(tmp_path) is True
    content = (tmp_path / autostart.SHORTCUT_NAME).read_text(encoding="utf-8")
    assert r"C:\apps\pisca-foto.exe" in content


def test_enable_is_idempotent(tmp_path):
    autostart.enable("cmd1", tmp_path)
    autostart.enable("cmd2", tmp_path)
    content = (tmp_path / autostart.SHORTCUT_NAME).read_text(encoding="utf-8")
    assert "cmd2" in content
    assert "cmd1" not in content


def test_disable_removes_launcher(tmp_path):
    autostart.enable("cmd", tmp_path)
    autostart.disable(tmp_path)
    assert autostart.is_enabled(tmp_path) is False


def test_disable_when_absent_is_noop(tmp_path):
    autostart.disable(tmp_path)  # should not raise
    assert autostart.is_enabled(tmp_path) is False


def test_startup_dir_uses_appdata(tmp_path, monkeypatch):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    expected = tmp_path / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    assert autostart.startup_dir() == expected
