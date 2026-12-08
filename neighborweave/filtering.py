from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Access:
    required: frozenset[str] = frozenset()
    forbidden: frozenset[str] = frozenset()
    exclude: frozenset[str] = frozenset()

    def __post_init__(self):
        for name in ('required', 'forbidden', 'exclude'):
            labels = getattr(self, name)
            if not isinstance(labels, frozenset) or any(not isinstance(label, str) or not label for label in labels):
                raise ValueError(f'{name} must be a frozenset of nonempty labels')

    def admit(self, vertex):
        item = vertex.item
        return (not vertex.withdrawn and item.key not in self.exclude and
                self.required <= item.tags and not self.forbidden & item.tags)
