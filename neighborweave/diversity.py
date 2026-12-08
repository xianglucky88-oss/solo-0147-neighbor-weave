from .metric import squared_distance


def diversify(origin, options, vertices, limit):
    vector = vertices[origin].item.vector
    ordered = sorted((squared_distance(vector, vertices[key].item.vector), key)
                     for key in set(options) if key != origin)
    chosen, deferred = [], []
    for distance, key in ordered:
        if len(chosen) == limit:
            break
        candidate = vertices[key].item.vector
        if any(squared_distance(candidate, vertices[kept].item.vector) < distance for kept in chosen):
            deferred.append(key)
        else:
            chosen.append(key)
    chosen.extend(deferred[:limit - len(chosen)])
    return tuple(chosen)
