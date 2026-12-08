from dataclasses import asdict, replace
import json
from threading import Barrier, Thread

from neighborweave import Access, Change, Conflict, Index, Item, Query, Settings, search
from neighborweave.budget_curve import sample_curve
from neighborweave.change_report import diff
from neighborweave.exact import exhaustive
from neighborweave.inspection import layout
from neighborweave.invariants import validate_graph
from neighborweave.persistence import dump, load


def build():
    index = Index(Settings(2, links=4, build_visits=24))
    points = (Item(f's{i:03}', (float(i), float(i % 7)), frozenset({'selected'} if i % 13 == 0 else {'bulk'}))
              for i in range(130))
    revision = index.apply(index.view(), Change(additions=tuple(points)))
    validate_graph(revision)
    return index, revision


def main():
    index, previous = build()
    ticket = Query((65., 2.), 4, None, Access(required=frozenset({'selected'})))
    retired = index.apply(previous, Change(withdrawals=('s065', previous.entry[0]) if previous.entry[0] != 's065' else ('s065',)))
    old, new = search(previous, ticket), search(retired, ticket)
    assert old.hits[0].item.key == 's065'
    assert new.hits == exhaustive(retired, ticket) and new.evaluated_ineligible > 100
    assert all(hit.item.key != 's065' for hit in new.hits)
    truncated = search(retired, replace(ticket, visit_limit=11))
    assert truncated.distances == 11 and not truncated.complete_scan
    packed = dump(retired)
    restored = load(packed)
    assert dump(restored) == packed and search(restored, ticket) == new
    try:
        load(packed.replace(b'"generation":2', b'"generation":9'))
    except ValueError:
        pass
    else:
        raise AssertionError('corrupt layout accepted')
    compact = index.compact(retired)
    validate_graph(compact)
    assert search(compact, ticket).hits == new.hits and not layout(compact).withdrawn
    assert len(diff(retired, compact).removed) == layout(retired).withdrawn
    gate = Barrier(2)
    outcomes = []

    def publish(key):
        gate.wait()
        try:
            index.apply(compact, Change(additions=(Item(key, (900., 900.)),)))
        except Conflict:
            outcomes.append('conflict')
        else:
            outcomes.append('published')

    threads = [Thread(target=publish, args=(key,)) for key in ('left', 'right')]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(outcomes) == ['conflict', 'published']
    curve = [(budget, asdict(value)) for budget, value in sample_curve(retired, ticket, (11, 42, 130))]
    print(json.dumps({'old_head': old.hits[0].item.key, 'new_hits': [h.item.key for h in new.hits],
                      'limited': truncated.distances, 'curve': curve, 'restore': search(restored, ticket).generation,
                      'layout': asdict(layout(compact)), 'writers': sorted(outcomes)}, sort_keys=True))


if __name__ == '__main__':
    main()
