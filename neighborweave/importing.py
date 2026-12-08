from types import MappingProxyType

from .heights import height
from .invariants import validate_graph
from .item import Item, validate
from .ring import splice
from .settings import Settings
from .snapshot import Snapshot
from .vertex import Vertex


def decode_layout(data):
    generation = data['generation']
    if type(generation) is not int or generation < 0:
        raise ValueError('invalid layout generation')
    settings = Settings(**data['settings'])
    vertices, order, ring = {}, [], {}
    for key, coordinates, tags, withdrawn in data['vertices']:
        item = validate(Item(key, tuple(coordinates), frozenset(tags)), settings.dimensions)
        if key in vertices or type(withdrawn) is not bool:
            raise ValueError('invalid stored vertex')
        vertices[key] = Vertex(item, height(key, settings.layers), withdrawn)
        splice(order, ring, key)
    levels = []
    for table in data['shortcuts']:
        if any(not isinstance(neighbours, list) for neighbours in table.values()):
            raise ValueError('shortcut rows must be arrays')
        levels.append(MappingProxyType({key: tuple(neighbours) for key, neighbours in table.items()}))
    entry = data['entry']
    if entry is not None and (not isinstance(entry, list) or len(entry) != 2 or type(entry[1]) is not int):
        raise ValueError('invalid stored entry point')
    snapshot = Snapshot(generation, settings, MappingProxyType(vertices), tuple(levels), MappingProxyType(ring),
                        tuple(order), tuple(entry) if entry is not None else None)
    validate_graph(snapshot)
    return snapshot
