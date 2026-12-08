from dataclasses import asdict


def encode_layout(snapshot):
    return {
        'generation': snapshot.generation,
        'settings': asdict(snapshot.settings),
        'vertices': [[key, list(snapshot.vertices[key].item.vector),
                      sorted(snapshot.vertices[key].item.tags), snapshot.vertices[key].withdrawn]
                     for key in snapshot.order],
        'shortcuts': [dict(table) for table in snapshot.levels],
        'entry': snapshot.entry,
    }
