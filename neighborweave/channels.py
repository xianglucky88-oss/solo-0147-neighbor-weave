def shortcuts(levels, level, key):
    return levels[level].get(key, ())


def edges(levels, links, level, key):
    neighbours = shortcuts(levels, level, key)
    if level:
        return neighbours
    before, after = links[key]
    return tuple(dict.fromkeys((*neighbours, *((before,) if before is not None else ()),
                                *((after,) if after is not None else ()))))
