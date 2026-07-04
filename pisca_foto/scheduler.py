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
