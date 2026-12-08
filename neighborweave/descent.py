from .channels import shortcuts


def descend(levels, entry, scorebook, stop=0):
    current, top = entry
    best = scorebook.rank(current)
    moves = 0
    for level in range(top, stop, -1):
        while not scorebook.exhausted:
            for neighbour in shortcuts(levels, level, current):
                candidate = scorebook.rank(neighbour)
                if candidate is not None and candidate < best:
                    best = candidate
            if best[1] == current:
                break
            current = best[1]
            moves += 1
    return current, moves
