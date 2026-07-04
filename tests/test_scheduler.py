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
