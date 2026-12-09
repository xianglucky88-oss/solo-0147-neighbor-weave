"""Verification for segmented (chunked) snapshot restore.

Run from the repository root:  python3 -B -m scratch.verify_segments
Exercises every byte cut point on a small export plus varied chunking on a
larger multi-generation index, failure paths and atomic Index.restore.
"""
import json
from random import Random

from neighborweave import Access, Change, Index, Item, Query, Settings, search
from neighborweave.exact import exhaustive
from neighborweave.invariants import validate_graph
from neighborweave.persistence import SegmentRestore, dump, load


def build_index(cycles, dims=3, seed=371):
    random = Random(seed)
    index = Index(Settings(dims, links=3, layers=4))
    head = index.view()
    for cycle in range(cycles):
        additions = tuple(
            Item(f'{cycle}.{i}', tuple(random.randrange(4) for _ in range(dims)),
                 frozenset({'rare'} if i % 4 == 0 else {'usual'}))
            for i in range(10))
        head = index.apply(head, Change(additions, ()))
        if cycle % 2:
            head = index.compact(head)
    return index, head


def reassemble(packed, cuts, spool_limit):
    restore = SegmentRestore(spool_limit=spool_limit)
    start = 0
    for cut in cuts:
        restore.accept(packed[start:cut])
        start = cut
    restore.accept(packed[start:])
    snapshot = restore.finish()
    # Calling finish twice returns the same validated snapshot, no re-decode.
    assert restore.finish() is snapshot
    assert restore.complete and restore.received == len(packed)
    restore.close()
    return snapshot


def queries_for(snapshot):
    out = []
    for vector in ((1., 2., 1.), (0., 0., 0.), (3., 1., 2.)):
        for budget in (1, 3, 12, 1000):
            for tags in (frozenset(), frozenset({'rare'}), frozenset({'usual'})):
                out.append(Query(vector, 5, budget, Access(required=tags)))
    return out


def assert_equivalent(restored, baseline_snapshot, packed):
    # Byte-for-byte identical re-export => same graph version and contents.
    assert dump(restored) == packed
    validate_graph(restored)
    for query in queries_for(baseline_snapshot):
        got, want = search(restored, query), search(baseline_snapshot, query)
        assert got == want, (query, got, want)
        # The distance budget is a hard cap on both paths.
        assert got.distances <= (query.visit_limit or got.distances)
        if query.visit_limit is None or query.visit_limit >= len(baseline_snapshot.vertices):
            assert got.hits == exhaustive(baseline_snapshot, query)


def test_every_cut_point():
    index, head = build_index(cycles=1)
    packed = dump(head)
    assert len(packed) < 4000, packed
    # Every possible single two-way split, plus fully 1-byte streaming.
    for cut in range(len(packed) + 1):
        restored = reassemble(packed, [cut], spool_limit=64)
        assert_equivalent(restored, head, packed)
    restored = reassemble(packed, list(range(1, len(packed))), spool_limit=64)
    assert_equivalent(restored, head, packed)
    print(f'every-cut-point OK ({len(packed)} bytes, {len(packed) + 2} partitions)')


def test_varied_chunking():
    index, head = build_index(cycles=8)
    packed = dump(head)
    sizes = [1, 2, 3, 5, 7, 13, 31, 64, 127, 1024, 4096, len(packed) + 10]
    for spool_limit in (64, 1 << 20):
        for size in sizes:
            cuts = list(range(size, len(packed), size))
            restored = reassemble(packed, cuts, spool_limit=spool_limit)
            assert_equivalent(restored, head, packed)
            # A full one-shot load must agree with every segmented restore.
            assert restored == load(packed)
    # Confirm the tiny spool actually rolled out to a real temp file on disk.
    restore = SegmentRestore(spool_limit=32)
    restore.accept(packed[:1000])
    assert getattr(restore._spool, '_rolled', False) is True
    restore.close()
    print(f'varied-chunking OK ({len(packed)} bytes, {len(sizes)} chunk sizes x 2 spools)')


def test_incomplete_keeps_old_index():
    index, old_head = build_index(cycles=4)
    packed = dump(build_index(cycles=5)[1])
    for drop in (1, 7, len(packed) // 2, len(packed) - 1):
        restore = SegmentRestore()
        restore.accept(packed[:-drop])
        try:
            restore.finish()
        except ValueError:
            pass
        else:
            raise AssertionError('incomplete snapshot was accepted')
        restore.close()
        assert index.view() is old_head  # online queries still see old version
    # An empty stream is likewise incomplete.
    restore = SegmentRestore()
    try:
        restore.finish()
    except ValueError:
        pass
    else:
        raise AssertionError('empty restore accepted')
    restore.close()
    print('incomplete-stream OK (old index untouched)')


def test_corruption_keeps_old_index():
    index, old_head = build_index(cycles=3)
    packed = dump(old_head)

    # 1) flipped byte -> digest or JSON failure
    flipped = bytearray(packed)
    flipped[len(flipped) // 2] ^= 0x01
    restore = SegmentRestore()
    middle = len(flipped) // 2
    restore.accept(bytes(flipped[:middle]))
    restore.accept(bytes(flipped[middle:]))
    try:
        restore.finish()
    except ValueError:
        pass
    else:
        raise AssertionError('corrupt bytes accepted')
    restore.close()
    assert index.view() is old_head

    # 2) structurally invalid graph but with a freshly recomputed digest
    envelope = json.loads(packed)
    envelope['contents']['shortcuts'][0][envelope['contents']['entry'][0]] = ['ghost']
    from neighborweave.persistence import canonical
    from hashlib import sha256
    body = envelope['contents']
    envelope['digest'] = sha256(canonical(body)).hexdigest()
    bad = canonical(envelope)
    restore = SegmentRestore()
    restore.accept(bad[:len(bad) // 2])
    restore.accept(bad[len(bad) // 2:])
    try:
        restore.finish()
    except ValueError:
        pass
    else:
        raise AssertionError('invalid graph with valid digest accepted')
    restore.close()
    assert index.view() is old_head
    print('corruption OK (digest & graph failures both rejected, old index untouched)')


def test_restore_publish_and_conflict():
    index, head = build_index(cycles=2)
    packed = dump(head)
    # A competing commit advances the head while the takeover stream is open.
    other = index.apply(head, Change(additions=(Item('late', (1., 1., 1.)),)))
    restore = SegmentRestore()
    restore.accept(packed[:len(packed) // 2])
    restore.accept(packed[len(packed) // 2:])
    projected = restore.finish()
    restore.close()
    try:
        index.restore(head, projected)  # head is stale now
    except Exception as exc:
        assert type(exc).__name__ == 'Conflict'
    else:
        raise AssertionError('stale restore was published')
    assert index.view() is other
    # Re-reading the current view and restoring against it publishes atomically.
    published = index.restore(index.view(), projected)
    assert published is projected and index.view() is projected
    assert dump(index.view()) == packed
    # Non-snapshot arguments are rejected before touching the lock/head.
    try:
        index.restore(index.view(), object())
    except ValueError:
        pass
    else:
        raise AssertionError('non-snapshot restore accepted')
    print('restore publish/conflict OK')


def test_session_lifecycle():
    index, head = build_index(cycles=1)
    packed = dump(head)
    with SegmentRestore(spool_limit=16) as restore:
        for cut in range(0, len(packed), 11):
            restore.accept(packed[cut:cut + 11])
        assert restore.received == len(packed)
        projected = restore.finish()
    assert_equivalent(projected, head, packed)
    # Reuse after close / after completion is rejected loudly.
    restore = SegmentRestore()
    restore.close()
    for call in (lambda: restore.accept(b'x'), restore.finish):
        try:
            call()
        except ValueError:
            pass
        else:
            raise AssertionError('closed session accepted work')
    done = SegmentRestore()
    done.accept(packed)
    done.finish()
    try:
        done.accept(b'x')
    except ValueError:
        pass
    else:
        raise AssertionError('completed session accepted more bytes')
    done.close()
    try:
        SegmentRestore().accept('not-bytes')
    except TypeError:
        pass
    else:
        raise AssertionError('non-byte segment accepted')
    print('session lifecycle OK')


if __name__ == '__main__':
    test_every_cut_point()
    test_varied_chunking()
    test_restore_publish_and_conflict()
    test_incomplete_keeps_old_index()
    test_corruption_keeps_old_index()
    test_session_lifecycle()
    print('ALL SEGMENTED-RESTORE CHECKS PASSED')
