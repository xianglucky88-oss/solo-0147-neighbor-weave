from heapq import nsmallest

from .hits import Hit
from .metric import squared_distance


def exhaustive(snapshot, query):
    target = query.prepare(snapshot.settings)
    ranks = ((squared_distance(vertex.item.vector, target), key)
             for key, vertex in snapshot.vertices.items() if query.access.admit(vertex))
    return tuple(Hit(snapshot.vertices[key].item, distance) for distance, key in nsmallest(query.k, ranks))
