/**
 * The levels the gateway's sources are served by.
 *
 * A list of levels is in serving order, and a level holds the ids of the
 * sources that share its work, in the order they are drawn. A source nobody
 * merged is a level of its own.
 */

export type AiSourceLevel = string[];

/**
 * The levels of a saved order.
 *
 * Args:
 *   order: Every source's id, in serving order.
 *   merged: The ids of each level of two sources or more.
 *
 * Returns:
 *   The levels, a merged one at the place of its first source.
 */
export function levelsOf(
  order: string[],
  merged: AiSourceLevel[],
): AiSourceLevel[] {
  const levels: AiSourceLevel[] = [];
  const placed = new Set<string>();
  for (const id of order) {
    if (placed.has(id)) {
      continue;
    }
    const group = merged.find((ids) => ids.includes(id)) ?? [id];
    const level = order.filter((other) => group.includes(other));
    level.forEach((member) => placed.add(member));
    levels.push(level);
  }
  return levels;
}

/**
 * Levels that hold exactly the known ids.
 *
 * Args:
 *   levels: The levels as saved or as edited.
 *   known: Every id with a place in the list.
 *   newFirst: The ids that go to the top while the levels lack them. Any
 *     other missing id goes to the end.
 *
 * Returns:
 *   The levels with the unknown ids gone and the missing ones added.
 */
export function settledLevels(
  levels: AiSourceLevel[],
  known: string[],
  newFirst: string[] = [],
): AiSourceLevel[] {
  const held = levels.flat();
  const missing = known.filter((id) => !held.includes(id));
  return [
    ...missing.filter((id) => newFirst.includes(id)).map((id) => [id]),
    ...visibleLevels(levels, known),
    ...missing.filter((id) => !newFirst.includes(id)).map((id) => [id]),
  ];
}

/** The levels with only the given ids, an emptied one left out. */
export function visibleLevels(
  levels: AiSourceLevel[],
  ids: string[],
): AiSourceLevel[] {
  return levels
    .map((level) => level.filter((id) => ids.includes(id)))
    .filter((level) => level.length > 0);
}

/** The levels with the one of `fromId` moved to the place of the one of
 * `toId`. */
export function withLevelMoved(
  levels: AiSourceLevel[],
  fromId: string,
  toId: string,
): AiSourceLevel[] {
  const fromIndex = levels.findIndex((level) => level.includes(fromId));
  const toIndex = levels.findIndex((level) => level.includes(toId));
  return withItemMoved(levels, fromIndex, toIndex);
}

/** The levels with a source moved to another's place inside their level. */
export function withSourceMoved(
  levels: AiSourceLevel[],
  fromId: string,
  toId: string,
): AiSourceLevel[] {
  return levels.map((level) =>
    level.includes(fromId)
      ? withItemMoved(level, level.indexOf(fromId), level.indexOf(toId))
      : level,
  );
}

/**
 * The levels with some sources merged into one.
 *
 * The new level stands at the place of its topmost source. A source leaves
 * the level it was in, and the rest of that level stays together.
 */
export function withSourcesMerged(
  levels: AiSourceLevel[],
  ids: string[],
): AiSourceLevel[] {
  const merged = levels.flat().filter((id) => ids.includes(id));
  const topmost = merged[0];
  return levels.flatMap((level) => {
    const rest = level.filter((id) => !ids.includes(id));
    const kept = rest.length > 0 ? [rest] : [];
    if (topmost === undefined || !level.includes(topmost)) {
      return kept;
    }
    return level[0] === topmost ? [merged, ...kept] : [...kept, merged];
  });
}

/** The levels with the one of `id` taken apart, each source a level. */
export function withLevelSplit(
  levels: AiSourceLevel[],
  id: string,
): AiSourceLevel[] {
  return levels.flatMap((level) =>
    level.includes(id) ? level.map((member) => [member]) : [level],
  );
}

/** The levels of two sources or more, as an order's write sends them. */
export function mergedLevels(levels: AiSourceLevel[]): AiSourceLevel[] {
  return levels.filter((level) => level.length > 1);
}

/** Whether two lists of levels are the same. */
export function isSameLevels(
  one: AiSourceLevel[],
  other: AiSourceLevel[],
): boolean {
  return JSON.stringify(one) === JSON.stringify(other);
}

function withItemMoved<Item>(
  list: Item[],
  fromIndex: number,
  toIndex: number,
): Item[] {
  const reordered = [...list];
  const moved = reordered.splice(fromIndex, 1);
  reordered.splice(toIndex, 0, ...moved);
  return reordered;
}
