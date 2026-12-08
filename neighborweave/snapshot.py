from dataclasses import dataclass
from types import MappingProxyType

from .settings import Settings


@dataclass(frozen=True, slots=True)
class Snapshot:
    generation: int
    settings: Settings
    vertices: MappingProxyType
    levels: tuple[MappingProxyType, ...]
    ring: MappingProxyType
    order: tuple[str, ...]
    entry: tuple[str, int] | None

    @classmethod
    def empty(cls, settings):
        empty = MappingProxyType({})
        return cls(0, settings, empty, (empty,) * settings.layers, empty, (), None)
