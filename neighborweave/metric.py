from math import fsum, isfinite


def normalized_input(coordinates, dimension):
    values = tuple(float(value) for value in coordinates)
    if len(values) != dimension or any(not isfinite(v) or abs(v) > 1e100 for v in values):
        raise ValueError('coordinate dimension or finite range does not match the index')
    return values


def squared_distance(first, second):
    return fsum((a - b) ** 2 for a, b in zip(first, second, strict=True))
