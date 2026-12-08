from .diversity import diversify
from .heights import height
from .layering import locate
from .ring import splice
from .vertex import Vertex


def insert(draft, item):
    level = height(item.key, draft.settings.layers)
    vertex = Vertex(item, level)
    options = [locate(draft, vertex, depth) for depth in range(level + 1)]
    draft.vertices[item.key] = vertex
    for depth, candidates in enumerate(options):
        table = draft.levels[depth]
        picked = diversify(item.key, candidates, draft.vertices, draft.settings.links)
        table[item.key] = picked
        for other in picked:
            table[other] = diversify(other, (*table[other], item.key), draft.vertices, draft.settings.links)
    splice(draft.order, draft.ring, item.key)
    if draft.entry is None or level > draft.entry[1]:
        draft.entry = item.key, level
