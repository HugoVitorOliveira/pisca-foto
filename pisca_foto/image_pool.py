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
