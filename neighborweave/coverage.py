from dataclasses import dataclass

from .exact import exhaustive
from .search import search


@dataclass(frozen=True, slots=True)
class Recall:
    expected: tuple[str, ...]
    obtained: tuple[str, ...]
    ratio: float
    visited: int


def measure(snapshot, query):
    reference = tuple(hit.item.key for hit in exhaustive(snapshot, query))
    observed = search(snapshot, query)
    selected = tuple(hit.item.key for hit in observed.hits)
    overlap = len(set(reference) & set(selected))
    return Recall(reference, selected, overlap / len(reference) if reference else 1.0, observed.distances)
