from bisect import bisect_left


def splice(order, links, key):
    index = bisect_left(order, key)
    before = order[index - 1] if index else None
    after = order[index] if index < len(order) else None
    if before is not None:
        links[before] = links[before][0], key
    if after is not None:
        links[after] = key, links[after][1]
    order.insert(index, key)
    links[key] = before, after
