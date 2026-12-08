from types import MappingProxyType

from .snapshot import Snapshot


class Draft:
    def __init__(self, snapshot):
        self.generation = snapshot.generation + 1
        self.settings = snapshot.settings
        self.vertices = dict(snapshot.vertices)
        self.levels = [dict(level) for level in snapshot.levels]
        self.ring = dict(snapshot.ring)
        self.order = list(snapshot.order)
        self.entry = snapshot.entry

    def freeze(self):
        return Snapshot(self.generation, self.settings, MappingProxyType(self.vertices.copy()),
                        tuple(MappingProxyType(level.copy()) for level in self.levels),
                        MappingProxyType(self.ring.copy()), tuple(self.order), self.entry)
