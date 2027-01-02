import {
  actualCostOf,
  compareAmounts,
  equivalentCostOf,
  successShareOf,
  tokensOf,
} from "./ai_usage";
import type { AiUsageCounters } from "./api_types";

/** The sorts the AI page's lists of usage offer, and their words. */

export type AiUsageSortKey =
  | "requests"
  | "tokens"
  | "actual_cost"
  | "equivalent_cost"
  | "success"
  | "name";

export const AI_USAGE_SORT_LABEL_KEYS: Record<AiUsageSortKey, string> = {
  requests: "ui.usage.sort_requests",
  tokens: "ui.usage.sort_tokens",
  actual_cost: "ui.usage.header_cost",
  equivalent_cost: "ui.usage.header_equivalent_cost",
  success: "ui.usage.sort_success",
  name: "ui.usage.sort_name",
};

/** What a row is sorted by. */
export interface AiUsageSortable {
  name: string;
  /** Undefined for a row with no usage in the range. */
  counters: AiUsageCounters | undefined;
}

/**
 * Sort rows by one of their figures, the highest first, or by name.
 *
 * Args:
 *   rows: The rows.
 *   key: The sort.
 *   cnyPerUsd: The exchange rate either cost is compared at; null for none.
 *   sortableOf: A row's name and counters.
 *
 * Returns:
 *   The rows sorted, equal ones by name. A row with no price comes last
 *   under either cost.
 */
export function sortedByUsage<Row>(
  rows: Row[],
  key: AiUsageSortKey,
  cnyPerUsd: number | null,
  sortableOf: (row: Row) => AiUsageSortable,
): Row[] {
  return rows
    .map((row) => ({ row, sortable: sortableOf(row) }))
    .sort(
      (a, b) =>
        compareFigures(
          a.sortable.counters,
          b.sortable.counters,
          key,
          cnyPerUsd,
        ) || a.sortable.name.localeCompare(b.sortable.name),
    )
    .map((entry) => entry.row);
}

function compareFigures(
  a: AiUsageCounters | undefined,
  b: AiUsageCounters | undefined,
  key: AiUsageSortKey,
  cnyPerUsd: number | null,
): number {
  switch (key) {
    case "requests":
      return (b?.requests ?? 0) - (a?.requests ?? 0);
    case "tokens":
      return tokensIn(b) - tokensIn(a);
    case "actual_cost":
      return compareAmounts(
        actualCostOf(a ?? {}),
        actualCostOf(b ?? {}),
        cnyPerUsd,
      );
    case "equivalent_cost":
      return compareAmounts(
        equivalentCostOf(a ?? {}),
        equivalentCostOf(b ?? {}),
        cnyPerUsd,
      );
    case "success":
      return successIn(b) - successIn(a);
    case "name":
      return 0;
  }
}

function tokensIn(counters: AiUsageCounters | undefined): number {
  return counters === undefined ? 0 : tokensOf(counters);
}

/** The success share, and -1 for a row with no request. */
function successIn(counters: AiUsageCounters | undefined): number {
  return counters === undefined ? -1 : (successShareOf(counters) ?? -1);
}
