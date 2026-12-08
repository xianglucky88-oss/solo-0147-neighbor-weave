import heapq


def explore(seed, adjacent, scorebook, cap=None):
    initial = scorebook.rank(seed)
    if initial is None:
        return (), 0
    queue = [initial]
    discovered = {seed}
    popped = 0
    while queue and (cap is None or popped < cap):
        _, key = heapq.heappop(queue)
        popped += 1
        for neighbour in adjacent(key):
            if neighbour in discovered:
                continue
            rank = scorebook.rank(neighbour)
            if rank is not None:
                discovered.add(neighbour)
                heapq.heappush(queue, rank)
    return tuple(sorted(scorebook.rank(key) for key in discovered)), popped
