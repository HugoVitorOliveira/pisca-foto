# pisca-foto Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Windows-focused Python app that runs invisibly in the background, shows a system-tray icon (ON/OFF), and at random configurable intervals flashes a random full-screen image ("subliminal" flash) from a managed folder.

**Architecture:** The tkinter event loop owns the main thread (a hidden root window drives all scheduling via `root.after` and all drawing). The pystray tray icon runs in a daemon thread and only mutates shared state or dispatches work back to the tkinter thread via `root.after_idle`. Pure logic (config, image pool, scheduler, autostart) is decoupled from GUI/OS so it can be unit-tested anywhere; GUI and tray are validated manually on Windows.

**Tech Stack:** Python 3.9+, tkinter (stdlib), Pillow, pystray, pytest (dev). PyInstaller for packaging.

## Global Constraints

- Target platform: **Windows** (primary). Dev/test may run on Linux; only autostart + packaging are Windows-specific.
- Runs with **no console window** (via `pythonw.exe` / PyInstaller `--windowed`). No blocking dialogs — errors go to `pisca-foto.log`, never a popup.
- Config file is **`config.ini`** (INI, `configparser`), editable by hand, kept **next to the executable** (not embedded).
- Images live in a folder (default `imagens/`) next to the executable; managed via Explorer.
- Config keys are Portuguese, verbatim: `pasta_imagens`, `intervalo_min_seg`, `intervalo_max_seg`, `duracao_flash_ms`, `iniciar_ativo`, `ajuste`.
- `ajuste` ∈ {`fit`, `stretch`, `center`}; default `fit`.
- Per flash: exactly **one** randomly-picked image, full-screen, black background, shown for `duracao_flash_ms` then destroyed.
- Interval between flashes: random integer seconds in `[intervalo_min_seg, intervalo_max_seg]`.
- Single primary monitor only. No image editor, no fades, no multi-image sequences.
- Package name: `pisca_foto`. All source under `pisca_foto/`, tests under `tests/`.

---

## File Structure

```
pisca-foto/
  pisca_foto/
    __init__.py
    config.py         # Config dataclass, load/create INI, validation
    image_pool.py     # ImagePool: scan folder, pick random image
    scheduler.py      # next_interval_seconds + FlashScheduler (GUI-agnostic)
    flasher.py        # Flasher: full-screen tkinter flash of one image
    tray.py           # build_icon: pystray menu wired to callbacks
    autostart.py      # Windows Startup-folder .bat enable/disable
    app.py            # AppState + run(): wires everything, owns tkinter mainloop
    __main__.py       # entry point: python -m pisca_foto
  tests/
    test_config.py
    test_image_pool.py
    test_scheduler.py
    test_autostart.py
  imagens/
    .gitkeep
  requirements.txt
  pyproject.toml       # pytest config + metadata
  run.vbs              # silent launcher (dev, source form)
  README.md
  .gitignore
```

---

### Task 1: Project scaffolding

**Files:**
- Create: `pisca_foto/__init__.py`
- Create: `requirements.txt`
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `imagens/.gitkeep`
- Create: `tests/__init__.py`
- Create: `tests/test_smoke.py`

**Interfaces:**
- Consumes: nothing.
- Produces: importable package `pisca_foto` with `__version__`; a runnable pytest setup.

- [ ] **Step 1: Create the package init**

`pisca_foto/__init__.py`:
```python
"""pisca-foto: flashes random images on screen for a cyber-art project."""

__version__ = "0.1.0"
```

- [ ] **Step 2: Create requirements and project metadata**

`requirements.txt`:
```
Pillow>=10.0
pystray>=0.19
```

`pyproject.toml`:
```toml
[project]
name = "pisca-foto"
version = "0.1.0"
requires-python = ">=3.9"
dependencies = ["Pillow>=10.0", "pystray>=0.19"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

`.gitignore`:
```
__pycache__/
*.pyc
.venv/
build/
dist/
*.spec
pisca-foto.log
config.ini
```

`imagens/.gitkeep`:
```
```

`tests/__init__.py`:
```python
```

- [ ] **Step 3: Write a smoke test**

`tests/test_smoke.py`:
```python
import pisca_foto


def test_package_imports():
    assert pisca_foto.__version__ == "0.1.0"
```

- [ ] **Step 4: Set up venv, install deps, run the smoke test**

Run:
```bash
cd pisca-foto
python -m venv .venv
. .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt pytest
pytest -v
```
Expected: `test_package_imports` PASSES.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "chore: scaffold pisca_foto package"
```

---

### Task 2: Config loading and validation

**Files:**
- Create: `pisca_foto/config.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `@dataclass class Config` with fields: `pasta_imagens: str`, `intervalo_min_seg: int`, `intervalo_max_seg: int`, `duracao_flash_ms: int`, `iniciar_ativo: bool`, `ajuste: str`.
  - `DEFAULTS: dict` (raw string values used to write the default INI).
  - `create_default_config(path: pathlib.Path) -> None` — writes a commented INI with defaults if the file does not already exist.
  - `load_config(path: pathlib.Path) -> Config` — creates the default file if missing, then parses/validates and returns a `Config`. Never raises on bad values; invalid values fall back to defaults and are logged via `logging.getLogger("pisca_foto")`.
  - Validation rules: non-integer numeric fields → default; `duracao_flash_ms` and intervals clamped to ≥ 1; if `intervalo_min_seg > intervalo_max_seg` they are swapped; `ajuste` not in {`fit`,`stretch`,`center`} → `fit`; `iniciar_ativo` parsed as boolean (`true/1/yes/on` → True).

- [ ] **Step 1: Write failing tests**

`tests/test_config.py`:
```python
from pathlib import Path

from pisca_foto.config import Config, load_config, create_default_config


def test_creates_default_file_when_missing(tmp_path):
    cfg_path = tmp_path / "config.ini"
    cfg = load_config(cfg_path)
    assert cfg_path.exists()
    assert cfg == Config(
        pasta_imagens="imagens",
        intervalo_min_seg=300,
        intervalo_max_seg=1800,
        duracao_flash_ms=200,
        iniciar_ativo=True,
        ajuste="fit",
    )


def test_reads_valid_values(tmp_path):
    cfg_path = tmp_path / "config.ini"
    cfg_path.write_text(
        "[pisca]\n"
        "pasta_imagens = fotos\n"
        "intervalo_min_seg = 10\n"
        "intervalo_max_seg = 20\n"
        "duracao_flash_ms = 150\n"
        "iniciar_ativo = false\n"
        "ajuste = center\n",
        encoding="utf-8",
    )
    cfg = load_config(cfg_path)
    assert cfg.pasta_imagens == "fotos"
    assert cfg.intervalo_min_seg == 10
    assert cfg.intervalo_max_seg == 20
    assert cfg.duracao_flash_ms == 150
    assert cfg.iniciar_ativo is False
    assert cfg.ajuste == "center"


def test_swaps_inverted_interval(tmp_path):
    cfg_path = tmp_path / "config.ini"
    cfg_path.write_text(
        "[pisca]\nintervalo_min_seg = 900\nintervalo_max_seg = 60\n",
        encoding="utf-8",
    )
    cfg = load_config(cfg_path)
    assert cfg.intervalo_min_seg == 60
    assert cfg.intervalo_max_seg == 900


def test_invalid_values_fall_back_to_defaults(tmp_path):
    cfg_path = tmp_path / "config.ini"
    cfg_path.write_text(
        "[pisca]\n"
        "intervalo_min_seg = abc\n"
        "duracao_flash_ms = -5\n"
        "ajuste = warp\n",
        encoding="utf-8",
    )
    cfg = load_config(cfg_path)
    assert cfg.intervalo_min_seg == 300
    assert cfg.duracao_flash_ms == 200
    assert cfg.ajuste == "fit"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_config.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'pisca_foto.config'`.

- [ ] **Step 3: Implement config.py**

`pisca_foto/config.py`:
```python
"""Load and validate the pisca-foto INI configuration."""

from __future__ import annotations

import configparser
import logging
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger("pisca_foto")

SECTION = "pisca"

DEFAULTS = {
    "pasta_imagens": "imagens",
    "intervalo_min_seg": "300",
    "intervalo_max_seg": "1800",
    "duracao_flash_ms": "200",
    "iniciar_ativo": "true",
    "ajuste": "fit",
}

VALID_AJUSTE = {"fit", "stretch", "center"}

DEFAULT_INI = """\
[pisca]
pasta_imagens     = imagens
intervalo_min_seg = 300      ; 5 min
intervalo_max_seg = 1800     ; 30 min
duracao_flash_ms  = 200      ; tempo que a imagem fica na tela
iniciar_ativo     = true     ; comeca em ON ou OFF
ajuste            = fit      ; fit (mantem proporcao) | stretch | center
"""


@dataclass
class Config:
    pasta_imagens: str
    intervalo_min_seg: int
    intervalo_max_seg: int
    duracao_flash_ms: int
    iniciar_ativo: bool
    ajuste: str


def create_default_config(path: Path) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(DEFAULT_INI, encoding="utf-8")


def _int_field(parser, key: str, minimum: int = 1) -> int:
    raw = parser.get(SECTION, key, fallback=DEFAULTS[key])
    default = int(DEFAULTS[key])
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        log.warning("config: valor invalido para %s=%r, usando %d", key, raw, default)
        return default
    if value < minimum:
        log.warning("config: %s=%d abaixo do minimo, usando %d", key, value, default)
        return default
    return value


def load_config(path: Path) -> Config:
    create_default_config(path)
    parser = configparser.ConfigParser(inline_comment_prefixes=(";", "#"))
    try:
        parser.read(path, encoding="utf-8")
    except configparser.Error as exc:
        log.warning("config: falha ao ler %s (%s), usando defaults", path, exc)
        parser = configparser.ConfigParser()
    if not parser.has_section(SECTION):
        parser.add_section(SECTION)

    pasta = parser.get(SECTION, "pasta_imagens", fallback=DEFAULTS["pasta_imagens"]).strip()
    min_seg = _int_field(parser, "intervalo_min_seg")
    max_seg = _int_field(parser, "intervalo_max_seg")
    if min_seg > max_seg:
        log.warning("config: intervalo min>max, invertendo (%d,%d)", min_seg, max_seg)
        min_seg, max_seg = max_seg, min_seg
    duracao = _int_field(parser, "duracao_flash_ms")

    ativo_raw = parser.get(SECTION, "iniciar_ativo", fallback=DEFAULTS["iniciar_ativo"])
    iniciar_ativo = str(ativo_raw).strip().lower() in {"true", "1", "yes", "on", "sim"}

    ajuste = parser.get(SECTION, "ajuste", fallback=DEFAULTS["ajuste"]).strip().lower()
    if ajuste not in VALID_AJUSTE:
        log.warning("config: ajuste invalido %r, usando 'fit'", ajuste)
        ajuste = "fit"

    return Config(
        pasta_imagens=pasta or DEFAULTS["pasta_imagens"],
        intervalo_min_seg=min_seg,
        intervalo_max_seg=max_seg,
        duracao_flash_ms=duracao,
        iniciar_ativo=iniciar_ativo,
        ajuste=ajuste,
    )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_config.py -v`
Expected: all 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pisca_foto/config.py tests/test_config.py
git commit -m "feat: config loading with validation and defaults"
```

---

### Task 3: Image pool

**Files:**
- Create: `pisca_foto/image_pool.py`
- Test: `tests/test_image_pool.py`

**Interfaces:**
- Consumes: nothing (takes a folder path and an optional rng).
- Produces:
  - `SUPPORTED_EXTS: frozenset[str]` = `{".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}`.
  - `class ImagePool`:
    - `__init__(self, folder: pathlib.Path, rng=random.Random())`
    - `reload(self) -> None` — rescans the folder, sorts results deterministically.
    - `list_images(self) -> list[pathlib.Path]` — current cached list (sorted).
    - `pick(self) -> Optional[pathlib.Path]` — random image, or `None` if the folder is empty/missing.

- [ ] **Step 1: Write failing tests**

`tests/test_image_pool.py`:
```python
import random

from pisca_foto.image_pool import ImagePool


def _touch(folder, name):
    (folder / name).write_bytes(b"x")


def test_lists_only_supported_images(tmp_path):
    _touch(tmp_path, "a.png")
    _touch(tmp_path, "b.JPG")
    _touch(tmp_path, "notes.txt")
    _touch(tmp_path, "c.webp")
    pool = ImagePool(tmp_path)
    names = sorted(p.name for p in pool.list_images())
    assert names == ["a.png", "b.JPG", "c.webp"]


def test_pick_returns_none_when_empty(tmp_path):
    pool = ImagePool(tmp_path)
    assert pool.pick() is None


def test_pick_returns_an_image(tmp_path):
    _touch(tmp_path, "only.png")
    pool = ImagePool(tmp_path, rng=random.Random(1))
    assert pool.pick().name == "only.png"


def test_reload_picks_up_new_files(tmp_path):
    pool = ImagePool(tmp_path)
    assert pool.list_images() == []
    _touch(tmp_path, "new.png")
    pool.reload()
    assert [p.name for p in pool.list_images()] == ["new.png"]


def test_missing_folder_is_empty(tmp_path):
    pool = ImagePool(tmp_path / "does-not-exist")
    assert pool.list_images() == []
    assert pool.pick() is None
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_image_pool.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'pisca_foto.image_pool'`.

- [ ] **Step 3: Implement image_pool.py**

`pisca_foto/image_pool.py`:
```python
"""Manage the pool of images to flash."""

from __future__ import annotations

import logging
import random
from pathlib import Path
from typing import List, Optional

log = logging.getLogger("pisca_foto")

SUPPORTED_EXTS = frozenset({".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"})


class ImagePool:
    def __init__(self, folder: Path, rng: random.Random | None = None):
        self._folder = Path(folder)
        self._rng = rng or random.Random()
        self._images: List[Path] = []
        self.reload()

    def reload(self) -> None:
        if not self._folder.is_dir():
            self._images = []
            return
        found = [
            p
            for p in self._folder.iterdir()
            if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
        ]
        self._images = sorted(found, key=lambda p: p.name.lower())
        log.info("image_pool: %d imagens em %s", len(self._images), self._folder)

    def list_images(self) -> List[Path]:
        return list(self._images)

    def pick(self) -> Optional[Path]:
        if not self._images:
            return None
        return self._rng.choice(self._images)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_image_pool.py -v`
Expected: all 5 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pisca_foto/image_pool.py tests/test_image_pool.py
git commit -m "feat: image pool with random pick and reload"
```

---

### Task 4: Scheduler (GUI-agnostic)

**Files:**
- Create: `pisca_foto/scheduler.py`
- Test: `tests/test_scheduler.py`

**Interfaces:**
- Consumes: nothing (all GUI/timing is injected).
- Produces:
  - `next_interval_seconds(min_seg: int, max_seg: int, rng) -> int` = `rng.randint(min_seg, max_seg)`.
  - `class FlashScheduler`:
    - `__init__(self, config_provider, schedule_fn, cancel_fn, flash_fn, rng=None)` where:
      - `config_provider() -> Config` returns the current config (re-read on each tick so reloads apply).
      - `schedule_fn(delay_ms: int, callback) -> handle` schedules `callback` after `delay_ms` and returns an opaque handle (in production, `root.after`).
      - `cancel_fn(handle) -> None` cancels a pending handle (in production, `root.after_cancel`).
      - `flash_fn() -> None` performs one flash (pick image + display).
    - `start(self) -> None` — mark running and schedule the next flash (cancels any pending first).
    - `stop(self) -> None` — mark not running and cancel any pending flash.
    - `trigger_now(self) -> None` — call `flash_fn()` immediately, independent of schedule (does not reschedule).
    - `is_running` property.
    - Internal `_fire()`: run `flash_fn()`, then if still running, schedule the next flash.

- [ ] **Step 1: Write failing tests**

`tests/test_scheduler.py`:
```python
from pisca_foto.config import Config
from pisca_foto.scheduler import FlashScheduler, next_interval_seconds


class FakeRng:
    def __init__(self, value):
        self.value = value

    def randint(self, a, b):
        return self.value


class FakeClock:
    """Records scheduled callbacks and lets tests fire them."""

    def __init__(self):
        self.pending = {}
        self._next = 0

    def schedule(self, delay_ms, cb):
        h = self._next
        self._next += 1
        self.pending[h] = (delay_ms, cb)
        return h

    def cancel(self, handle):
        self.pending.pop(handle, None)

    def fire(self, handle):
        delay, cb = self.pending.pop(handle)
        cb()


def _cfg():
    return Config("imagens", 10, 30, 200, True, "fit")


def test_next_interval_uses_rng():
    assert next_interval_seconds(10, 30, FakeRng(17)) == 17


def test_start_schedules_using_config_interval():
    clock = FakeClock()
    sched = FlashScheduler(_cfg, clock.schedule, clock.cancel, lambda: None, FakeRng(12))
    sched.start()
    assert len(clock.pending) == 1
    (delay_ms, _cb) = next(iter(clock.pending.values()))
    assert delay_ms == 12 * 1000


def test_fire_flashes_then_reschedules():
    clock = FakeClock()
    flashes = []
    sched = FlashScheduler(_cfg, clock.schedule, clock.cancel, lambda: flashes.append(1), FakeRng(12))
    sched.start()
    handle = next(iter(clock.pending))
    clock.fire(handle)
    assert flashes == [1]
    assert len(clock.pending) == 1  # rescheduled


def test_stop_cancels_pending_and_prevents_reschedule():
    clock = FakeClock()
    flashes = []
    sched = FlashScheduler(_cfg, clock.schedule, clock.cancel, lambda: flashes.append(1), FakeRng(12))
    sched.start()
    sched.stop()
    assert clock.pending == {}
    assert sched.is_running is False


def test_trigger_now_flashes_without_scheduling():
    clock = FakeClock()
    flashes = []
    sched = FlashScheduler(_cfg, clock.schedule, clock.cancel, lambda: flashes.append(1), FakeRng(12))
    sched.trigger_now()
    assert flashes == [1]
    assert clock.pending == {}
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_scheduler.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'pisca_foto.scheduler'`.

- [ ] **Step 3: Implement scheduler.py**

`pisca_foto/scheduler.py`:
```python
"""Schedule flashes at random intervals, decoupled from the GUI toolkit."""

from __future__ import annotations

import logging
import random

log = logging.getLogger("pisca_foto")


def next_interval_seconds(min_seg: int, max_seg: int, rng: random.Random) -> int:
    return rng.randint(min_seg, max_seg)


class FlashScheduler:
    def __init__(self, config_provider, schedule_fn, cancel_fn, flash_fn, rng=None):
        self._config_provider = config_provider
        self._schedule_fn = schedule_fn
        self._cancel_fn = cancel_fn
        self._flash_fn = flash_fn
        self._rng = rng or random.Random()
        self._handle = None
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self) -> None:
        self._cancel_pending()
        self._running = True
        self._schedule_next()

    def stop(self) -> None:
        self._running = False
        self._cancel_pending()

    def trigger_now(self) -> None:
        self._flash_fn()

    def _schedule_next(self) -> None:
        cfg = self._config_provider()
        seconds = next_interval_seconds(
            cfg.intervalo_min_seg, cfg.intervalo_max_seg, self._rng
        )
        log.info("scheduler: proximo flash em %d s", seconds)
        self._handle = self._schedule_fn(seconds * 1000, self._fire)

    def _fire(self) -> None:
        self._handle = None
        try:
            self._flash_fn()
        finally:
            if self._running:
                self._schedule_next()

    def _cancel_pending(self) -> None:
        if self._handle is not None:
            self._cancel_fn(self._handle)
            self._handle = None
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_scheduler.py -v`
Expected: all 5 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pisca_foto/scheduler.py tests/test_scheduler.py
git commit -m "feat: GUI-agnostic flash scheduler"
```

---

### Task 5: Autostart (Windows Startup folder)

**Files:**
- Create: `pisca_foto/autostart.py`
- Test: `tests/test_autostart.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `SHORTCUT_NAME = "pisca-foto.bat"`.
  - `startup_dir() -> pathlib.Path` — the current user's Windows Startup folder (`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`). Testable on any OS via `APPDATA` env var.
  - `is_enabled(startup: Path, name: str = SHORTCUT_NAME) -> bool` — whether the launcher exists.
  - `enable(command: str, startup: Path, name: str = SHORTCUT_NAME) -> None` — writes a `.bat` that runs `command` (e.g. the exe path or `pythonw -m pisca_foto`). Creates the folder if needed.
  - `disable(startup: Path, name: str = SHORTCUT_NAME) -> None` — removes the launcher if present.
- Design note: a `.bat` in the Startup folder is dependency-free (no pywin32) and enough to auto-launch. The functions take `startup` explicitly so file logic is unit-testable; `app.py` passes `startup_dir()` in production.

- [ ] **Step 1: Write failing tests**

`tests/test_autostart.py`:
```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_autostart.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'pisca_foto.autostart'`.

- [ ] **Step 3: Implement autostart.py**

`pisca_foto/autostart.py`:
```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_autostart.py -v`
Expected: all 6 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add pisca_foto/autostart.py tests/test_autostart.py
git commit -m "feat: Windows autostart via Startup-folder launcher"
```

---

### Task 6: Flasher (full-screen tkinter flash)

**Files:**
- Create: `pisca_foto/flasher.py`

**Interfaces:**
- Consumes: `Config` (via a `config_provider` callable) for `duracao_flash_ms` and `ajuste`; a tkinter root (`tk.Tk`).
- Produces:
  - `class Flasher`:
    - `__init__(self, root: tk.Tk, config_provider)`
    - `flash(self, image_path: pathlib.Path) -> None` — show `image_path` full-screen on the primary monitor, black background, positioned per `ajuste`, for `duracao_flash_ms`, then destroy. Must be called on the tkinter thread. Catches and logs image-load errors (skip, no popup).
- Notes:
  - `fit` = scale preserving aspect ratio to fit the screen; `stretch` = fill screen ignoring ratio; `center` = original size centered. Any leftover area is black.
  - Uses a borderless `Toplevel` (`overrideredirect(True)`) so it never appears in the taskbar; `-topmost` true; geometry set to full screen.
  - Keeps a reference to the `PhotoImage` on the Toplevel to avoid garbage collection.

- [ ] **Step 1: Implement flasher.py**

`pisca_foto/flasher.py`:
```python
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
```

- [ ] **Step 2: Manual smoke test (needs a display)**

Put a real image at `imagens/test.png`, then run:
```bash
python -c "import tkinter as tk; from pisca_foto.config import Config; from pisca_foto.flasher import Flasher; r=tk.Tk(); r.withdraw(); f=Flasher(r, lambda: Config('imagens',1,1,600,True,'fit')); r.after(200, lambda: f.flash(__import__('pathlib').Path('imagens/test.png'))); r.after(1200, r.destroy); r.mainloop()"
```
Expected: the image flashes full-screen for ~0.6s then disappears; no window in the taskbar; no console error. Try `ajuste` values `stretch` and `center` by editing the inline `Config`.

- [ ] **Step 3: Commit**

```bash
git add pisca_foto/flasher.py
git commit -m "feat: full-screen image flasher"
```

---

### Task 7: Tray icon

**Files:**
- Create: `pisca_foto/tray.py`

**Interfaces:**
- Consumes: a small `controller` object exposing the callbacks the menu needs (defined in `app.py`, Task 8). Required attributes/methods:
  - `is_enabled() -> bool`
  - `toggle() -> None`
  - `flash_now() -> None`
  - `open_folder() -> None`
  - `reload() -> None`
  - `is_autostart() -> bool`
  - `toggle_autostart() -> None`
  - `quit() -> None`
- Produces:
  - `build_icon(controller) -> pystray.Icon` — builds the tray icon with a dynamic menu. The status line and checkmarks read live from the controller.
  - `_make_image(enabled: bool) -> PIL.Image.Image` — a simple 64×64 icon (green dot when ON, gray when OFF).
- Note: pystray menu items use callables for `text`/`checked` so they reflect current state each time the menu opens. After a toggle, call `icon.update_menu()` (the controller does this in Task 8).

- [ ] **Step 1: Implement tray.py**

`pisca_foto/tray.py`:
```python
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
```

- [ ] **Step 2: Manual smoke test (needs a tray/display)**

```bash
python -c "
import pisca_foto.tray as t
class C:
    _on=True; _auto=False
    def is_enabled(self): return self._on
    def toggle(self): self._on=not self._on; icon.icon=t._make_image(self._on); icon.update_menu()
    def flash_now(self): print('flash')
    def open_folder(self): print('open')
    def reload(self): print('reload')
    def is_autostart(self): return self._auto
    def toggle_autostart(self): self._auto=not self._auto; icon.update_menu()
    def quit(self): icon.stop()
icon=t.build_icon(C()); icon.run()
"
```
Expected: a tray icon appears; the menu shows the ON/OFF status line, toggling flips the label and icon color, "Iniciar com o Windows" shows a checkmark that toggles, and "Sair" exits.

- [ ] **Step 3: Commit**

```bash
git add pisca_foto/tray.py
git commit -m "feat: system-tray icon and menu"
```

---

### Task 8: App wiring and entry point

**Files:**
- Create: `pisca_foto/app.py`
- Create: `pisca_foto/__main__.py`
- Create: `run.vbs`

**Interfaces:**
- Consumes: `config.load_config`, `image_pool.ImagePool`, `scheduler.FlashScheduler`, `flasher.Flasher`, `tray.build_icon`, `autostart`.
- Produces:
  - `class AppController` — the object passed to `build_icon` (implements every method listed in Task 7's interface). It owns `Config`, `ImagePool`, `Flasher`, `FlashScheduler`, the tkinter `root`, and the `pystray.Icon`.
  - `run() -> None` — bootstraps everything: resolve base dir, load config, build components, start the tray thread, and enter the tkinter mainloop on the main thread.
- Threading contract:
  - tkinter `root` is created and `mainloop()`-ed on the **main thread**; `root.withdraw()` hides it.
  - The pystray icon runs on a **daemon thread** (`threading.Thread(target=icon.run, daemon=True)`).
  - Tray callbacks run on the tray thread, so every action that touches tkinter (flash, scheduler start/stop, quit) is marshalled onto the tkinter thread with `root.after_idle(...)`.
  - `flash_fn` passed to the scheduler: pick from the pool and, if not `None`, call `flasher.flash`.
- Base dir: `Path(sys.argv[0]).resolve().parent` when frozen (PyInstaller) else the current working directory; `config.ini` and the images folder are resolved relative to it. Logging is configured to `pisca-foto.log` in that base dir.

- [ ] **Step 1: Implement app.py**

`pisca_foto/app.py`:
```python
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
        self._icon = build_icon(self)
        self._enabled = self._config.iniciar_ativo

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
```

- [ ] **Step 2: Implement the entry point**

`pisca_foto/__main__.py`:
```python
from pisca_foto.app import run

if __name__ == "__main__":
    run()
```

- [ ] **Step 3: Create the silent dev launcher**

`run.vbs` (double-click on Windows to launch with no console window; runs from the source folder):
```vbscript
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
sh.Run "pythonw -m pisca_foto", 0, False
```

- [ ] **Step 4: Run the full test suite**

Run: `pytest -v`
Expected: all tests from Tasks 1–5 PASS (config, image_pool, scheduler, autostart, smoke).

- [ ] **Step 5: Manual integration test**

Put a couple of images in `imagens/`, set a short interval for testing:
```
intervalo_min_seg = 3
intervalo_max_seg = 5
duracao_flash_ms  = 300
```
Then run `python -m pisca_foto`. Expected:
- Tray icon appears (green = ON).
- Every 3–5s a random image flashes full-screen for ~0.3s.
- "Pausar" stops the flashes and turns the icon gray; "Ativar" resumes.
- "Piscar agora" flashes immediately.
- "Abrir pasta de imagens" opens the folder.
- "Recarregar" picks up a newly added image and edited interval.
- "Iniciar com o Windows" toggles a checkmark (verify `pisca-foto.bat` appears/disappears in `shell:startup` on Windows).
- "Sair" exits cleanly (no lingering process).

- [ ] **Step 6: Commit**

```bash
git add pisca_foto/app.py pisca_foto/__main__.py run.vbs
git commit -m "feat: wire app, tray thread, and tkinter mainloop"
```

---

### Task 9: Packaging and docs

**Files:**
- Create: `README.md`
- Modify: `.gitignore` (already ignores `build/`, `dist/`, `*.spec` from Task 1 — verify)

**Interfaces:**
- Consumes: the finished app.
- Produces: build instructions and user docs. No code.

- [ ] **Step 1: Write README.md**

`README.md`:
````markdown
# pisca-foto

App que roda invisível no Windows e, em intervalos aleatórios, pisca uma imagem
aleatória em tela cheia. Projeto de arte cibernética. Controlado por um ícone
discreto na bandeja (ON/OFF).

## Instalar (a partir do código)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Rodar

- Silencioso (sem console): dê dois cliques em `run.vbs`.
- Ou: `pythonw -m pisca_foto`

## Configurar

Edite `config.ini` (criado automaticamente ao lado do app na primeira execução):

```ini
[pisca]
pasta_imagens     = imagens
intervalo_min_seg = 300      ; 5 min
intervalo_max_seg = 1800     ; 30 min
duracao_flash_ms  = 200      ; tempo que a imagem fica na tela
iniciar_ativo     = true     ; comeca em ON ou OFF
ajuste            = fit      ; fit | stretch | center
```

Coloque as imagens na pasta `imagens/` (ou use "Abrir pasta de imagens" no
menu da bandeja). Formatos: png, jpg, jpeg, bmp, gif, webp. Depois de mexer na
pasta ou no `config.ini`, use "Recarregar imagens e config".

## Menu da bandeja

Status ON/OFF · Ativar/Pausar · Piscar agora · Abrir pasta de imagens ·
Recarregar imagens e config · Iniciar com o Windows · Sair.

## Gerar o .exe (PyInstaller)

```bash
pip install pyinstaller
pyinstaller --noconfirm --windowed --onefile --name pisca-foto pisca_foto/__main__.py
```

O executável fica em `dist/pisca-foto.exe`. Coloque ao lado dele a pasta
`imagens/` e (opcional) um `config.ini`; se não houver `config.ini`, ele é
criado com os defaults na primeira execução. `--windowed` garante que não
aparece console.

## Iniciar com o Windows

Use "Iniciar com o Windows" no menu da bandeja. Ele cria/remove um
`pisca-foto.bat` na pasta de Inicialização do usuário
(`shell:startup`) que lança o app ao logar.

## Logs

Erros e eventos ficam em `pisca-foto.log`, ao lado do app. Nada aparece em
janela/popup.
````

- [ ] **Step 2: Verify build works (on Windows)**

Run:
```bash
pip install pyinstaller
pyinstaller --noconfirm --windowed --onefile --name pisca-foto pisca_foto/__main__.py
```
Expected: `dist/pisca-foto.exe` is produced. Copy `imagens/` next to it, double-click, and confirm the tray icon appears and flashes work (same checks as Task 8 Step 5).

- [ ] **Step 3: Commit**

```bash
git add README.md .gitignore
git commit -m "docs: README with usage, packaging, and autostart"
```

---

## Self-Review

**Spec coverage:**
- Background, no console → `pythonw`/`--windowed`, `run.vbs`, README (Tasks 8, 9). ✓
- Tray icon with ON/OFF + toggle → Tasks 7, 8. ✓
- Subliminal full-screen flash, configurable duration → Task 6. ✓
- Random interval in [min,max] → Task 4. ✓
- One random image per flash → `ImagePool.pick` (Task 3), used in `_do_flash` (Task 8). ✓
- Image folder + tray "open folder"/"reload" → Tasks 3, 7, 8. ✓
- Simple INI config → Task 2. ✓
- .exe (PyInstaller) + autostart → Tasks 5, 9. ✓
- Error handling to log, no popups → config (Task 2), flasher (Task 6), logging setup (Task 8). ✓
- Primary monitor only, no editor/fades/sequences → respected throughout. ✓

**Placeholder scan:** No TBD/TODO; every code step contains full code. ✓

**Type consistency:** `config_provider`, `schedule_fn/cancel_fn/flash_fn`, `Config` field names, `ImagePool.pick`, and the controller method names in Task 7 match their uses in Task 8. `_make_image` is defined in `tray.py` and imported in `app.py`. ✓
