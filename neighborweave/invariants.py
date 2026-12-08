from .heights import height


def validate_graph(snapshot):
    keys = set(snapshot.vertices)
    if tuple(sorted(keys)) != snapshot.order or keys != snapshot.ring.keys():
        raise ValueError('base traversal order does not match vertices')
    for position, key in enumerate(snapshot.order):
        expected_before = snapshot.order[position - 1] if position else None
        expected_after = snapshot.order[position + 1] if position + 1 < len(snapshot.order) else None
        if snapshot.ring[key] != (expected_before, expected_after):
            raise ValueError(f'broken base traversal at {key}')
        if snapshot.vertices[key].height != height(key, snapshot.settings.layers):
            raise ValueError(f'invalid height for {key}')
    if len(snapshot.levels) != snapshot.settings.layers:
        raise ValueError('wrong layer count')
    for depth, table in enumerate(snapshot.levels):
        expected = {key for key, vertex in snapshot.vertices.items() if vertex.height >= depth}
        if table.keys() != expected:
            raise ValueError(f'invalid membership in layer {depth}')
        for key, neighbours in table.items():
            if (len(neighbours) > snapshot.settings.links or len(neighbours) != len(set(neighbours))
                    or key in neighbours or not expected.issuperset(neighbours)):
                raise ValueError(f'invalid shortcuts for {key} in layer {depth}')
    if not keys:
        if snapshot.entry is not None:
            raise ValueError('empty index has an entry point')
    else:
        highest = max(vertex.height for vertex in snapshot.vertices.values())
        if snapshot.entry is None or snapshot.entry[1] != highest or snapshot.entry[0] not in snapshot.levels[highest]:
            raise ValueError('entry point must lie on highest layer')
