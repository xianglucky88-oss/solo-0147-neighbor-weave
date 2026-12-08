from dataclasses import replace

from .draft import Draft
from .insert import insert
from .snapshot import Snapshot


def compact(snapshot):
    if all(not vertex.withdrawn for vertex in snapshot.vertices.values()):
        return snapshot
    draft = Draft(Snapshot.empty(snapshot.settings))
    for key in snapshot.order:
        vertex = snapshot.vertices[key]
        if not vertex.withdrawn:
            insert(draft, vertex.item)
    return replace(draft.freeze(), generation=snapshot.generation + 1)
