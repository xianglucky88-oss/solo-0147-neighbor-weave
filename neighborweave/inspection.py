from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Layout:
    live: int
    withdrawn: int
    nodes_per_layer: tuple[int, ...]
    edges_per_layer: tuple[int, ...]
    max_fanout: tuple[int, ...]


def layout(snapshot):
    dead = sum(vertex.withdrawn for vertex in snapshot.vertices.values())
    return Layout(len(snapshot.vertices) - dead, dead, tuple(map(len, snapshot.levels)),
                  tuple(sum(map(len, table.values())) for table in snapshot.levels),
                  tuple(max(map(len, table.values()), default=0) for table in snapshot.levels))
