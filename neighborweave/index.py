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

    def restore(self, expected, projected):
        """Atomically publish a snapshot decoded from a (possibly segmented) export.

        ``projected`` is a :class:`~neighborweave.snapshot.Snapshot` produced by
        :func:`neighborweave.persistence.load` or
        :class:`neighborweave.persistence.SegmentRestore`. All digest and graph
        validation happens before this call, so a rejected takeover never
        disturbs the head that keeps serving online queries.
        """
        if not isinstance(projected, Snapshot):
            raise ValueError('restore requires a validated snapshot')
        return self._publish(expected, projected)
