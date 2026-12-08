from dataclasses import dataclass

from .metric import normalized_input


@dataclass(frozen=True, slots=True)
class Item:
    key: str
    vector: tuple[float, ...]
    tags: frozenset[str] = frozenset()


def validate(item, dimension):
    if not isinstance(item.key, str) or not item.key:
        raise ValueError('item key must be a nonempty string')
    if isinstance(item.tags, str):
        raise ValueError('tags must be a collection of individual labels')
    labels = frozenset(item.tags)
    if any(not isinstance(tag, str) or not tag for tag in labels):
        raise ValueError('item tags must be nonempty strings')
    return Item(item.key, normalized_input(item.vector, dimension), labels)
