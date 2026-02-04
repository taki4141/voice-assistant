import threading
import time
import uuid


class TimerEntry:
    def __init__(self, timer_id: str, end_time: float, label: str, timer: threading.Timer) -> None:
        self.timer_id = timer_id
        self.end_time = end_time
        self.label = label
        self.timer = timer


class AssistantState:
    def __init__(self) -> None:
        self.is_on = True
        self._last_missed_spoken = 0.0
        self.missed_cooldown = 8.0
        self.last_response = ""
        self._timers: dict[str, TimerEntry] = {}
        self._reminders: list[str] = []
        self.pending_action: str | None = None
        self.pending_action_expires = 0.0
        self.pending_input: str | None = None
        self.voice_mode = "normal"

    def turn_on(self) -> None:
        self.is_on = True

    def turn_off(self) -> None:
        self.is_on = False

    def set_last_response(self, text: str) -> None:
        self.last_response = text or ""

    def add_reminder(self, text: str) -> None:
        if text:
            self._reminders.append(text)

    def list_reminders(self) -> list[str]:
        return list(self._reminders)

    def add_timer(self, seconds: int, label: str, on_fire) -> str:
        timer_id = uuid.uuid4().hex[:8]
        end_time = time.monotonic() + seconds

        def _fire() -> None:
            self._timers.pop(timer_id, None)
            on_fire(timer_id, label, seconds)

        timer = threading.Timer(seconds, _fire)
        self._timers[timer_id] = TimerEntry(timer_id, end_time, label, timer)
        timer.start()
        return timer_id

    def cancel_all_timers(self) -> int:
        timers = list(self._timers.values())
        for entry in timers:
            entry.timer.cancel()
        self._timers.clear()
        return len(timers)

    def list_timers(self) -> list[tuple[str, int]]:
        now = time.monotonic()
        results: list[tuple[str, int]] = []
        for entry in self._timers.values():
            remaining = max(0, int(entry.end_time - now))
            label = entry.label or f"Timer {entry.timer_id}"
            results.append((label, remaining))
        return sorted(results, key=lambda item: item[1])

    def set_pending_action(self, action: str, ttl: float = 12.0) -> None:
        self.pending_action = action
        self.pending_action_expires = time.monotonic() + ttl

    def consume_pending_action(self, action: str) -> bool:
        if self.pending_action != action:
            return False
        if time.monotonic() > self.pending_action_expires:
            self.pending_action = None
            return False
        self.pending_action = None
        return True

    def should_say_missed(self) -> bool:
        now = time.monotonic()
        if now - self._last_missed_spoken >= self.missed_cooldown:
            self._last_missed_spoken = now
            return True
        return False
