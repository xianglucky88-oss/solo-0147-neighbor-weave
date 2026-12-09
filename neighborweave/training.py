from dataclasses import dataclass
from math import fsum

from .margin import PairLoss, TrainingQuery, negative, positive
from .metric import normalized_weights
from .shard import Shard

MEAN = 'mean'
SUM = 'sum'


@dataclass(frozen=True, slots=True)
class BatchReport:
    loss: float
    gradient: tuple[float, ...]
    pairs: tuple[PairLoss, ...]
    queries: int
    valid_pairs: int
    weights: tuple[float, ...]
    reduction: str = MEAN


def catalog_generation(shards):
    versions = {shard.generation for shard in shards}
    if len(versions) != 1:
        raise ValueError('shards must belong to one catalog generation')
    return versions.pop()


def catalog_ownership(shards):
    """Every catalog item belongs to exactly one shard; overlapping shards are a setup error."""
    seen = {}
    for shard in shards:
        for key in shard.keys:
            if key in seen:
                raise ValueError(f'item {key!r} is owned by more than one shard')
            seen[key] = shard.name
    return seen


def merge_rankings(rankings, generation):
    """Merge the per-shard rankings of one query into the catalog-wide ordering.

    Every item must arrive from a shard holding the same catalog generation; an item that
    shows up in more than one ranking must be described identically.  Hits sort by
    (distance, key), so equal distances keep catalog key order and the merge is independent
    of how the catalog was split and in which order the shards delivered their results.
    """
    collected = {}
    for ranking in rankings:
        if getattr(ranking, 'generation', None) != generation:
            raise ValueError('shards must belong to one catalog generation')
        for hit in ranking.hits:
            existing = collected.get(hit.key)
            if existing is None:
                collected[hit.key] = hit
            elif (existing.distance, existing.tags) != (hit.distance, hit.tags):
                raise ValueError(f'item {hit.key!r} reported differently by two shards')
    return tuple(sorted(collected.values(), key=lambda hit: (hit.distance, hit.key)))


def as_shards(catalog):
    """Accept one whole catalog (Snapshot or Index) in place of an explicit shard set."""
    if isinstance(catalog, Shard):
        return [catalog]
    if hasattr(catalog, 'view') and callable(catalog.view):
        catalog = catalog.view()
    if hasattr(catalog, 'vertices') and hasattr(catalog, 'order'):
        return [Shard.from_snapshot('catalog', catalog)]
    raise ValueError('catalog must be a Shard, Snapshot or Index')


def batch_loss(shards, queries, margin, weights=None, reduction=MEAN):
    """Return the batch margin loss and its gradient with respect to coordinate distance weights.

    Distance is the weighted sum of squared per-coordinate differences.  For every query the
    positive is the farthest visible same-label item and the negative is the nearest other-label
    item that lies farther than the positive with a gap below the margin.  Each valid pair
    contributes equally to the batch, its loss is margin minus the positive/negative distance
    gap, and only the pairs that were actually selected contribute to the gradient.  Shards keep
    their raw vectors; the trainer only receives rankings and per-item squared offsets.
    """
    if isinstance(shards, Shard) or (not isinstance(shards, (list, tuple, set)) and not hasattr(shards, '__iter__')):
        shards = as_shards(shards)
    else:
        shards = list(shards)
        if not shards:
            raise ValueError('batch_loss requires a nonempty collection of shards')
        if any(not all(hasattr(s, name) for name in ('keys', 'generation', 'dimensions', 'owns', 'rank', 'offsets'))
               for s in shards):
            raise ValueError('batch_loss requires shards exposing keys, generation, dimensions, owns, rank and offsets')
    queries = tuple(queries)
    if any(not isinstance(q, TrainingQuery) for q in queries):
        raise ValueError('training queries must be TrainingQuery values')
    if not isinstance(margin, (int, float)) or isinstance(margin, bool) or not margin > 0:
        raise ValueError('margin must be a positive number')
    if reduction not in (MEAN, SUM):
        raise ValueError('reduction must be mean or sum')
    generation = catalog_generation(shards)
    catalog_ownership(shards)
    dimensions = {shard.dimensions for shard in shards}
    if len(dimensions) != 1:
        raise ValueError('shards must agree on the catalog dimension')
    dimension = dimensions.pop()
    weights = normalized_weights((1.0,) * dimension if weights is None else weights, dimension)
    pairs, entries = [], []
    for number, query in enumerate(queries):
        target = query.prepare(dimension)
        ranked = [shard.rank(target, query.access, weights) for shard in shards]
        merged = merge_rankings(ranked, generation)
        chosen_positive = positive(merged, query.label)
        if chosen_positive is None:
            continue
        chosen_negative = negative(merged, query.label, chosen_positive, margin)
        if chosen_negative is None:
            continue
        loss = margin - (chosen_negative.distance - chosen_positive.distance)
        owners = _owners(shards, chosen_positive.key, chosen_negative.key)
        pairs.append(PairLoss(number, query.label, chosen_positive.key, chosen_negative.key,
                              chosen_positive.distance, chosen_negative.distance, loss))
        entries.append((loss, owners[0].offsets(chosen_positive.key, target),
                        owners[1].offsets(chosen_negative.key, target)))
    if not entries:
        return BatchReport(0.0, (0.0,) * dimension, (), len(queries), 0, weights, reduction)
    divisor = float(len(entries)) if reduction == MEAN else 1.0
    gradient = tuple(fsum(pos[coordinate] - neg[coordinate] for _, pos, neg in entries) / divisor
                     for coordinate in range(dimension))
    return BatchReport(fsum(loss for loss, _, _ in entries) / divisor, gradient, tuple(pairs),
                       len(queries), len(entries), weights, reduction)


def _owners(shards, champion, challenger):
    sources = []
    for key in (champion, challenger):
        matches = [shard for shard in shards if shard.owns(key)]
        if len(matches) != 1:
            raise ValueError(f'item {key!r} must be owned by exactly one shard')
        sources.append(matches[0])
    return tuple(sources)

