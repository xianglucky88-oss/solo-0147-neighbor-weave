from .metric import squared_distance


class Scorebook:
    def __init__(self, vertices, target, limit):
        self.vertices = vertices
        self.target = target
        self.limit = limit
        self.distances = {}

    def rank(self, key):
        if key not in self.distances:
            if self.limit is not None and len(self.distances) >= self.limit:
                return None
            self.distances[key] = squared_distance(self.vertices[key].item.vector, self.target)
        return self.distances[key], key

    @property
    def exhausted(self):
        return self.limit is not None and len(self.distances) >= self.limit
