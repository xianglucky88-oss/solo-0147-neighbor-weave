from dataclasses import dataclass
from itertools import islice


@dataclass(frozen=True, slots=True)
class Hit:
    item: object
    distance: float


@dataclass(frozen=True, slots=True)
class Retrieved:
    generation: int
    hits: tuple[Hit, ...]
    distances: int
    moves: int
    expanded: int
    evaluated_ineligible: int
    complete_scan: bool


def arrange(ranks, vertices, query):
    allowed = (Hit(vertices[key].item, distance) for distance, key in ranks if query.access.admit(vertices[key]))
    return tuple(islice(allowed, query.k))
