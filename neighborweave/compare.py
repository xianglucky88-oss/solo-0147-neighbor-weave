from dataclasses import dataclass

from .coverage import measure


@dataclass(frozen=True, slots=True)
class Summary:
    count: int
    total_distances: int
    mean_recall: float
    underserved: int


def benchmark(snapshot, queries):
    rows = [measure(snapshot, query) for query in queries]
    return Summary(len(rows), sum(row.visited for row in rows),
                   sum(row.ratio for row in rows) / len(rows) if rows else 1.0,
                   sum(len(row.obtained) < len(row.expected) for row in rows))
