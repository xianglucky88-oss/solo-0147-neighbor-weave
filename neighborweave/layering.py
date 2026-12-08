from .channels import edges
from .descent import descend
from .frontier import explore
from .scorebook import Scorebook


def locate(draft, vertex, level):
    if draft.entry is None or draft.entry[1] < level:
        return ()
    vector = vertex.item.vector
    descent_scores = Scorebook(draft.vertices, vector, None)
    start, _ = descend(draft.levels, draft.entry, descent_scores, stop=level)
    local_scores = Scorebook(draft.vertices, vector, draft.settings.build_visits)
    candidates, _ = explore(start, lambda key: edges(draft.levels, draft.ring, level, key), local_scores)
    return tuple(key for _, key in candidates if not draft.vertices[key].withdrawn)
