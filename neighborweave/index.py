from threading import Lock

from .change import evolve
from .rebuild import compact
from .snapshot import Snapshot


class Conflict(ValueError):
    pass


class Index:
    def __init__(self, settings):
        self._head = Snapshot.empty(settings)
        self._lock = Lock()

    def view(self):
        with self._lock:
            return self._head

    def _publish(self, expected, projected):
        with self._lock:
            if self._head is not expected:
                raise Conflict('index advanced while the change was prepared')
            self._head = projected
            return projected

    def apply(self, expected, change):
        return self._publish(expected, evolve(expected, change))

    def compact(self, expected):
        return self._publish(expected, compact(expected))
