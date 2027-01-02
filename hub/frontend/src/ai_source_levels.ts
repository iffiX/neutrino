/**
 * The levels the gateway's sources are served by.
 *
 * A list of levels is in serving order, and a level holds the ids of the
 * sources that share its work, in the order they are drawn. A source nobody
 * merged is a level of its own.
 */

export type AiSourceLevel = string[];

/**
 * Edited levels that hold exactly the ids of the saved ones.
 *
 * Args:
 *   levels: The levels as edited.
 *   known: Every id of the saved levels.
 *   newFirst: The ids that go to the top while the levels lack them. Any
 *     other one goes to the end.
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

/** Whether two lists of levels are the same. A level has no order inside. */
export function isSameLevels(
  one: AiSourceLevel[],
  other: AiSourceLevel[],
): boolean {
  return (
    JSON.stringify(one.map((level) => [...level].sort())) ===
    JSON.stringify(other.map((level) => [...level].sort()))
  );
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
