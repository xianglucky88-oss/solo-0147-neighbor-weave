"""Backup-node takeover via byte-slice segmented snapshot restore.

The takeover node receives an existing export in arbitrary byte slices while
its spare memory is only slightly larger than the index itself. Segments are
spooled instead of buffered whole, and the live (old) index keeps answering
queries until a complete, checksum- and graph-validated snapshot is published.

Run from the repository root:  python3 -B -m examples.segmented_takeover
"""
import json
from hashlib import sha256

from neighborweave import Access, Change, Index, Item, Query, Settings, search
from neighborweave.exact import exhaustive
from neighborweave.persistence import SegmentRestore, canonical, dump

TICKET = Query((1., 2., 1.), 5, 42, Access(required=frozenset({'usual'})))
CHUNK_SIZES = (1, 7, 64)


def build_generations():
    index = Index(Settings(3, links=3, layers=4))
    head = index.view()
    for cycle in range(5):
        additions = tuple(Item(f'{cycle}.{i}', (float(cycle), float(i % 4), 0.5),
                               frozenset({'rare'} if i % 4 == 0 else {'usual'}))
                          for i in range(10))
        head = index.apply(head, Change(additions))
        if cycle % 2:
            head = index.compact(head)
    return index, head


def stream(restore, packed, size):
    for start in range(0, len(packed), size):
        restore.accept(packed[start:start + size])


def main():
    # The takeover node serves an older generation; a newer export arrives from
    # the source node as a byte stream, without ever touching this live index.
    index, old_head = build_generations()
    source, source_head = build_generations()
    newer = source.apply(source_head, Change(additions=(
        Item('late.0', (2., 2., 2.), frozenset({'usual'})),
        Item('late.1', (0., 0., 0.), frozenset({'rare'})),
    )))
    packed = dump(newer)
    assert index.view() is old_head

    # Cut points deliberately walk through every byte offset over several runs.
    for size in CHUNK_SIZES:
        with SegmentRestore(spool_limit=64) as restore:
            stream(restore, packed, size)
            assert restore.received == len(packed)
            assert index.view() is old_head  # not published yet: old index serves traffic
            projected = restore.finish()
        assert dump(projected) == packed
        answer = search(projected, TICKET)
        assert answer == search(newer, TICKET)
        assert answer.hits == exhaustive(newer, TICKET)
    expected_hits = [hit.item.key for hit in search(newer, TICKET).hits]

    # An incomplete stream must never displace the live snapshot.
    with SegmentRestore() as restore:
        stream(restore, packed[:-3], 16)
        try:
            restore.finish()
        except ValueError:
            incomplete_rejected = True
        else:
            raise AssertionError('truncated export was accepted')
    assert index.view() is old_head

    # A checksum-valid but structurally invalid graph is rejected as well.
    envelope = json.loads(packed)
    entry_key = envelope['contents']['entry'][0]
    envelope['contents']['shortcuts'][0][entry_key] = ['missing']
    body = envelope['contents']
    envelope['digest'] = sha256(canonical(body)).hexdigest()
    bad = canonical(envelope)
    with SegmentRestore() as restore:
        stream(restore, bad, 19)
        try:
            restore.finish()
        except ValueError:
            invalid_rejected = True
        else:
            raise AssertionError('invalid graph with a fresh digest was accepted')
    assert index.view() is old_head

    # Only a fully validated snapshot is atomically published over the old head.
    with SegmentRestore() as restore:
        stream(restore, packed, 37)
        projected = restore.finish()
    published = index.restore(index.view(), projected)
    assert index.view() is published
    restored_hits = [hit.item.key for hit in search(index.view(), TICKET).hits]
    assert restored_hits == expected_hits

    print(json.dumps({
        'export_bytes': len(packed),
        'old_generation': old_head.generation,
        'restored_generation': published.generation,
        'neighbors_under_budget': expected_hits,
        'incomplete_rejected': incomplete_rejected,
        'invalid_graph_rejected': invalid_rejected,
        'served_throughout': old_head.generation,
        'chunk_sizes': list(CHUNK_SIZES),
    }, sort_keys=True))


if __name__ == '__main__':
    main()
