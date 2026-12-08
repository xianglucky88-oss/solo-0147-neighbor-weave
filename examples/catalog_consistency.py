from dataclasses import replace
import json
from random import Random
import sys

from neighborweave import Access, Change, Index, Item, Query, Settings, search
from neighborweave.compare import benchmark
from neighborweave.exact import exhaustive
from neighborweave.invariants import validate_graph
from neighborweave.persistence import canonical, dump, load
from hashlib import sha256


def model():
    random = Random(371)
    index = Index(Settings(3, links=3, layers=4))
    active = {}
    old_views = []
    for cycle in range(8):
        additions = tuple(Item(f'{cycle}.{i}', tuple(random.randrange(4) for _ in range(3)),
                               frozenset({'rare'} if i % 4 == 0 else {'usual'})) for i in range(12))
        withdrawn = tuple(sorted(active)[::9])
        updated = index.apply(index.view(), Change(additions, withdrawn))
        for key in withdrawn:
            del active[key]
        active.update((item.key, item) for item in additions)
        if cycle % 2:
            updated = index.compact(updated)
        validate_graph(updated)
        old_views.append((updated, set(active)))
    checks = 0
    for revision, expected in old_views:
        for tags in (frozenset({'rare'}), frozenset({'usual'}), frozenset()):
            query = Query((1., 2., 1.), 100, None, Access(required=tags))
            result = search(revision, query)
            assert result.hits == exhaustive(revision, query)
            assert {hit.item.key for hit in result.hits} == {key for key in expected if tags <= revision.vertices[key].item.tags}
            assert all(search(revision, replace(query, visit_limit=limit)).distances <= limit for limit in (1, 3, 12))
            checks += 1
    summary = benchmark(index.view(), (Query((1., 1., 1.), 8, None),))
    assert summary.mean_recall == 1
    return {'validated_queries': checks, 'live': len(active)}


def corruption():
    index = Index(Settings(1, links=2))
    expected = index.apply(index.view(), Change((Item('oy', (2,)), Item('sk', (3,)))))
    envelope = json.loads(dump(expected))
    body = envelope['contents']
    body['shortcuts'][0]['oy'] = ['unknown']
    envelope['digest'] = sha256(canonical(body)).hexdigest()
    try:
        load(canonical(envelope))
    except ValueError:
        assert index.view() is expected
    else:
        raise AssertionError('a valid checksum masked an invalid graph')
    return {'load_rejected': True, 'generation': expected.generation}


if __name__ == '__main__':
    inspections = {'model': model, 'corruption': corruption}
    print(json.dumps({k: inspections[k]() for k in sys.argv[1:] or inspections}, sort_keys=True))
