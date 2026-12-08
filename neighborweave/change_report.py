from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ChangeReport:
    inserted: tuple[str, ...]
    retired: tuple[str, ...]
    removed: tuple[str, ...]
    changed_shortcuts: int


def diff(previous, current):
    if previous.settings != current.settings:
        raise ValueError('cannot compare snapshots with different graph settings')
    older, newer = previous.vertices, current.vertices
    shared = older.keys() & newer.keys()
    changed = sum(old.get(key) != new.get(key) for old, new in zip(previous.levels, current.levels, strict=True)
                  for key in old.keys() | new.keys())
    return ChangeReport(tuple(sorted(newer.keys() - older.keys())),
                        tuple(sorted(key for key in shared if not older[key].withdrawn and newer[key].withdrawn)),
                        tuple(sorted(older.keys() - newer.keys())), changed)
