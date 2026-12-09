from dataclasses import dataclass
from math import fsum
import json
from random import Random

from neighborweave import Change, Index, Item, Shard, Settings, TrainingQuery, batch_loss


@dataclass(frozen=True, slots=True)
class Reference:
    loss: float
    gradient: tuple[float, ...]
    pairs: tuple[tuple, ...]


def catalog(seed, count):
    random = Random(seed)
    index = Index(Settings(3, links=3, layers=4))
    items = tuple(Item(f'p{i:03}', tuple(round(random.uniform(-2, 2), 6) for _ in range(3)),
                       frozenset({f'c{i % 3}'})) for i in range(count))
    return index.apply(index.view(), Change(additions=items))


def training_queries(seed, dimensions, count):
    random = Random(seed)
    return tuple(TrainingQuery(tuple(round(random.uniform(-2, 2), 6) for _ in range(dimensions)), f'c{i % 3}')
                 for i in range(count))


def reference(snapshot, queries, margin, weights, reduction='mean'):
    """Brute force over the intact catalog, independent of any sharding."""
    def distance(target, vector):
        return fsum(weight * (a - b) ** 2 for weight, a, b in zip(weights, target, vector))

    losses, selected = [], []
    for number, query in enumerate(queries):
        target = query.vector
        admitted = [(key, distance(target, snapshot.vertices[key].item.vector))
                    for key in snapshot.order if query.access.admit(snapshot.vertices[key])]
        same = [row for row in admitted if query.label in snapshot.vertices[row[0]].item.tags]
        other = [row for row in admitted if query.label not in snapshot.vertices[row[0]].item.tags]
        if not same:
            continue
        positive = min(same, key=lambda row: (-row[1], row[0]))
        band = [row for row in other if positive[1] < row[1] < positive[1] + margin]
        if not band:
            continue
        negative = min(band, key=lambda row: (row[1], row[0]))
        loss = margin - (negative[1] - positive[1])
        losses.append(loss)
        selected.append((number, query.label, positive[0], negative[0], loss))
    divisor = len(losses) or 1 if reduction == 'mean' else 1
    gradient = []
    for coordinate in range(len(weights)):
        terms = []
        for number, _, positive, negative, _ in selected:
            query = queries[number].vector
            pos_offset = (snapshot.vertices[positive].item.vector[coordinate] - query[coordinate]) ** 2
            neg_offset = (snapshot.vertices[negative].item.vector[coordinate] - query[coordinate]) ** 2
            terms.append(pos_offset - neg_offset)
        gradient.append(fsum(terms) / divisor)
    return Reference(fsum(losses) / divisor if losses else 0.0, tuple(gradient), tuple(selected))


def partitions(keys):
    return {
        'keys_mod_3': {name: keys[offset::3] for offset, name in enumerate('abc')},
        'contiguous_halves': {'left': keys[:len(keys) // 2], 'right': keys[len(keys) // 2:]},
        'interleaved_pairs': {'odd': keys[1::2], 'even': keys[0::2]},
        'singletons': {f'w{position}': (key,) for position, key in enumerate(keys)},
    }


def tie_catalog():
    """a and c are equidistant same-label contenders, b and d equidistant other-label ones."""
    index = Index(Settings(2, links=2))
    return index.apply(index.view(), Change(additions=(
        Item('a', (1., 0.), frozenset({'l'})), Item('b', (-1., 0.), frozenset({'l'})),
        Item('c', (0., 2.), frozenset({'m'})), Item('d', (0., -2.), frozenset({'m'}))))) 


def main():
    snapshot = catalog(7, 40)
    queries = training_queries(811, 3, 12)
    weights, margin = (0.25, 1.5, 0.75), 3.0
    expected = reference(snapshot, queries, margin, weights)
    whole = batch_loss((Shard.from_snapshot('whole', snapshot),), queries, margin, weights)
    assert whole.loss == expected.loss and whole.gradient == expected.gradient
    assert tuple((p.query, p.label, p.positive, p.negative, p.loss) for p in whole.pairs) == expected.pairs
    assert whole.valid_pairs > 0

    verified = {}
    for layout, partition in partitions(snapshot.order).items():
        shards = {name: Shard.from_snapshot(name, snapshot, keys) for name, keys in partition.items()}
        outcomes = [batch_loss([shards[name] for name in order], queries, margin, weights)
                    for order in (tuple(shards), tuple(reversed(shards)), tuple(sorted(shards)))]
        assert all((o.loss, o.gradient, o.pairs) == (whole.loss, whole.gradient, whole.pairs)
                   for o in outcomes)
        verified[layout] = {'shards': len(shards), 'delivery_orders': 3, 'valid_pairs': whole.valid_pairs}

    ties_snapshot = tie_catalog()
    tie_query = (TrainingQuery((0., 0.), 'l'),)
    tie = batch_loss((Shard.from_snapshot('whole', ties_snapshot),), tie_query, 4.0, (1., 1.))
    assert [(p.positive, p.negative) for p in tie.pairs] == [('a', 'c')]
    halves = [Shard.from_snapshot(name, ties_snapshot, keys)
              for name, keys in (('one', ('a', 'c')), ('two', ('b', 'd')))]
    assert batch_loss(halves, tie_query, 4.0, (1., 1.)).pairs == tie.pairs
    assert batch_loss(halves[::-1], tie_query, 4.0, (1., 1.)).pairs == tie.pairs

    summed = batch_loss((Shard.from_snapshot('only', snapshot),), queries, margin, weights, reduction='sum')
    deltas = [abs(summed.loss - whole.loss * whole.valid_pairs)]
    deltas.extend(abs(a - b * whole.valid_pairs) for a, b in zip(summed.gradient, whole.gradient))
    assert fsum(deltas) < 1e-9

    report = {
        'generation': snapshot.generation,
        'queries': whole.queries,
        'valid_pairs': whole.valid_pairs,
        'loss': whole.loss,
        'gradient': list(whole.gradient),
        'pairs': [{'query': p.query, 'positive': p.positive, 'negative': p.negative, 'loss': p.loss}
                  for p in whole.pairs],
        'matches_reference': True,
        'layouts': verified,
        'ties': [{'positive': tie.pairs[0].positive, 'negative': tie.pairs[0].negative}],
        'sum_matches_mean': True,
        'weight_update': [round(w - 0.1 * g, 12) for w, g in zip(weights, whole.gradient)],
    }
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
