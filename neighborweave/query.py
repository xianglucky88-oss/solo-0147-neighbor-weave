from dataclasses import dataclass

from .filtering import Access
from .metric import normalized_input


@dataclass(frozen=True, slots=True)
class Query:
    vector: tuple[float, ...]
    k: int
    visit_limit: int | None
    access: Access = Access()

    def prepare(self, settings):
        if type(self.k) is not int or self.k < 1:
            raise ValueError('k must be a positive integer')
        if self.visit_limit is not None and (type(self.visit_limit) is not int or self.visit_limit < 1):
            raise ValueError('visit_limit must be positive')
        return normalized_input(self.vector, settings.dimensions)
