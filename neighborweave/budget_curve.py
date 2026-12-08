from dataclasses import replace

from .coverage import measure


def sample_curve(snapshot, query, limits):
    rows = []
    previous = 0
    for limit in limits:
        if type(limit) is not int or limit <= previous:
            raise ValueError('visit limits must be strictly increasing positive integers')
        rows.append((limit, measure(snapshot, replace(query, visit_limit=limit))))
        previous = limit
    return tuple(rows)
