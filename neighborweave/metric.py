from math import fsum, isfinite


def normalized_input(coordinates, dimension):
    values = tuple(float(value) for value in coordinates)
    if len(values) != dimension or any(not isfinite(v) or abs(v) > 1e100 for v in values):
        raise ValueError('coordinate dimension or finite range does not match the index')
    return values


def normalized_weights(weights, dimension):
    values = tuple(float(weight) for weight in weights)
    if len(values) != dimension or any(not isfinite(v) or v < 0 for v in values):
        raise ValueError('coordinate weights must be finite, nonnegative and match the dimension')
    return values


def squared_distance(first, second):
    return fsum((a - b) ** 2 for a, b in zip(first, second, strict=True))


def weighted_distance(first, second, weights):
    return fsum(weight * (a - b) ** 2 for a, b, weight in zip(first, second, weights, strict=True))


def squared_offsets(first, second):
    return tuple((a - b) ** 2 for a, b in zip(first, second, strict=True))
