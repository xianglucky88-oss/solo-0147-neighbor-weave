from dataclasses import dataclass

from .filtering import Access
from .metric import normalized_input


@dataclass(frozen=True, slots=True)
class TrainingQuery:
    """A labeled query used to fit the retrieval distance."""

    vector: tuple[float, ...]
    label: str
    access: Access = Access()

    def __post_init__(self):
        if not isinstance(self.label, str) or not self.label:
            raise ValueError('training query label must be a nonempty string')
        if not isinstance(self.access, Access):
            raise ValueError('training query access must be an Access')

    def prepare(self, dimensions):
        return normalized_input(self.vector, dimensions)


@dataclass(frozen=True, slots=True)
class PairLoss:
    query: int
    label: str
    positive: str
    negative: str
    positive_distance: float
    negative_distance: float
    loss: float


def positive(hits, label):
    """The farthest visible same-label item; equal distances keep catalog key order."""
    candidates = [hit for hit in hits if label in hit.tags]
    if not candidates:
        return None
    return min(candidates, key=lambda hit: (-hit.distance, hit.key))


def negative(hits, label, anchor, margin):
    """The nearest other-label item within the margin band beyond the positive."""
    candidates = [hit for hit in hits if label not in hit.tags
                  and anchor.distance < hit.distance < anchor.distance + margin]
    if not candidates:
        return None
    return min(candidates, key=lambda hit: (hit.distance, hit.key))

