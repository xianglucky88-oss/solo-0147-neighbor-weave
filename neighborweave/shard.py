from dataclasses import dataclass

from .filtering import Access
from .metric import normalized_weights, squared_offsets, weighted_distance


@dataclass(frozen=True, slots=True)
class LocalHit:
    key: str
    distance: float
    tags: frozenset[str]


@dataclass(frozen=True, slots=True)
class LocalRanking:
    shard: str
    generation: int
    hits: tuple[LocalHit, ...]


class Shard:
    """One worker of a catalog.

    A shard owns the original vectors and only ever reports rankings (keys, distances and
    tags).  For the few items that a training pair selects it can additionally expose the
    per-coordinate squared offsets needed to assemble the weight gradient, without handing
    out any raw vector.
    """

    def __init__(self, name, generation, settings, vertices, order):
        if not isinstance(name, str) or not name:
            raise ValueError('shard name must be a nonempty string')
        self.name = name
        self.generation = generation
        self.settings = settings
        self._vertices = dict(vertices)
        self._order = tuple(order)
        if set(self._order) != set(self._vertices):
            raise ValueError('shard order and vertices disagree')

    @classmethod
    def from_snapshot(cls, name, snapshot, keys=None):
        if not isinstance(name, str) or not name:
            raise ValueError('shard name must be a nonempty string')
        if keys is None:
            selected = snapshot.order
        else:
            wanted = set(keys)
            selected = tuple(key for key in snapshot.order if key in wanted)
            if set(selected) != wanted:
                raise ValueError('shard keys must all exist in the snapshot')
        vertices = {key: snapshot.vertices[key] for key in selected}
        return cls(name, snapshot.generation, snapshot.settings, vertices, selected)

    @property
    def keys(self):
        return self._order

    @property
    def dimensions(self):
        return self.settings.dimensions

    def owns(self, key):
        return key in self._vertices

    def rank(self, target, access, weights):
        """Rank every locally admitted item by (distance, catalog key)."""
        if not isinstance(access, Access):
            raise ValueError('access must be an Access')
        weights = normalized_weights(weights, self.dimensions)
        if len(target) != self.dimensions:
            raise ValueError('query dimension does not match the shard')
        hits = [LocalHit(key, weighted_distance(self._vertices[key].item.vector, target, weights),
                         self._vertices[key].item.tags)
                for key in self._order if access.admit(self._vertices[key])]
        hits.sort(key=lambda hit: (hit.distance, hit.key))
        return LocalRanking(self.name, self.generation, tuple(hits))

    def offsets(self, key, target):
        """Per-coordinate squared differences for one selected item; the raw vector stays here."""
        if key not in self._vertices:
            raise ValueError(f'item {key!r} does not belong to shard {self.name!r}')
        if len(target) != self.dimensions:
            raise ValueError('query dimension does not match the shard')
        return squared_offsets(self._vertices[key].item.vector, target)
