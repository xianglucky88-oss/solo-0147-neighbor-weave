from dataclasses import dataclass, replace

from .draft import Draft
from .insert import insert
from .item import validate


@dataclass(frozen=True, slots=True)
class Change:
    additions: tuple = ()
    withdrawals: tuple[str, ...] = ()


def evolve(snapshot, change):
    items = tuple(validate(item, snapshot.settings.dimensions) for item in change.additions)
    add_keys = {item.key for item in items}
    gone = set(change.withdrawals)
    if len(add_keys) != len(items) or len(gone) != len(change.withdrawals):
        raise ValueError('duplicate mutation in one change')
    if add_keys & snapshot.vertices.keys():
        raise ValueError('existing keys are reserved until compacted')
    if any(key not in snapshot.vertices or snapshot.vertices[key].withdrawn for key in gone):
        raise ValueError('withdrawals require live keys')
    if not items and not gone:
        return snapshot
    draft = Draft(snapshot)
    for key in gone:
        draft.vertices[key] = replace(draft.vertices[key], withdrawn=True)
    for item in items:
        insert(draft, item)
    return draft.freeze()
