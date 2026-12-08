from .channels import edges
from .descent import descend
from .frontier import explore
from .hits import Retrieved, arrange
from .scorebook import Scorebook


def search(snapshot, query):
    target = query.prepare(snapshot.settings)
    if snapshot.entry is None:
        return Retrieved(snapshot.generation, (), 0, 0, 0, 0, True)
    scores = Scorebook(snapshot.vertices, target, query.visit_limit)
    seed, moves = descend(snapshot.levels, snapshot.entry, scores)
    _, expanded = explore(seed, lambda key: edges(snapshot.levels, snapshot.ring, 0, key), scores)
    rank = sorted((distance, key) for key, distance in scores.distances.items())
    hits = arrange(rank, snapshot.vertices, query)
    skipped = sum(not query.access.admit(snapshot.vertices[key]) for key in scores.distances)
    return Retrieved(snapshot.generation, hits, len(rank), moves, expanded, skipped,
                     len(rank) == len(snapshot.vertices))
