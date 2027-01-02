"""The levels the gateway's sources serve in.

A list of levels is in serving order, and a level is the list of the ids of
the sources that share its work. The accounts have levels of their own, before
those of the providers and the machines' engines (hub_components/ai.md, "How a
request routes").

Pure.
"""


def source_ids(levels: list) -> list:
    """Every id of the levels, level by level.

    Args:
        levels: The levels, a list of ids each.

    Returns:
        The ids, in serving order.
    """
    return [source_id for level in levels for source_id in level]


def kept_levels(levels: list, ids) -> list:
    """The levels with the given ids alone.

    Args:
        levels: The levels, a list of ids each.
        ids: The ids that stay.

    Returns:
        The levels, an emptied one left out.
    """
    kept = [[source_id for source_id in level if source_id in ids] for level in levels]
    return [level for level in kept if level]


def level_mismatch(levels: list, ids) -> "dict | None":
    """Why levels do not hold every id exactly once, if they do not.

    Args:
        levels: The levels, a list of ids each.
        ids: Every id they must hold.

    Returns:
        ``{missing, unknown, duplicate}``, the ids left out, the ids of no
        source and the ones named twice; None when nothing is wrong.
    """
    named = source_ids(levels)
    mismatch = {
        "missing": sorted(set(ids) - set(named)),
        "unknown": sorted(set(named) - set(ids)),
        "duplicate": sorted(
            {source_id for source_id in named if named.count(source_id) > 1}
        ),
    }
    return mismatch if any(mismatch.values()) else None
