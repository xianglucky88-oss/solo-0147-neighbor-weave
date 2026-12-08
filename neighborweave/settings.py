from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    dimensions: int
    links: int = 5
    layers: int = 5
    build_visits: int = 48

    def __post_init__(self):
        for key in ('dimensions', 'links', 'layers', 'build_visits'):
            value = getattr(self, key)
            if type(value) is not int or value < 1:
                raise ValueError(f'{key} must be a positive integer')
        if self.layers > 24:
            raise ValueError('at most 24 layers')
