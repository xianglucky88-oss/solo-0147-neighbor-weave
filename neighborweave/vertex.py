from dataclasses import dataclass

from .item import Item


@dataclass(frozen=True, slots=True)
class Vertex:
    item: Item
    height: int
    withdrawn: bool = False
