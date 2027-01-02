import { t } from "./i18n";
import type {
  AiUsageAmounts,
  AiUsageBucket,
  AiUsageCounters,
  AiUsageHealthBucket,
  AiUsageRange,
} from "./api_types";

/**
 * Derived readings for the AI usage widgets.
 *
 * The API sends raw counters; every ratio, per-day average and bucket layout
 * is computed here so each widget guards division by zero exactly once and an
 * empty box renders an em dash instead of NaN.
 */

/** How many days each range spans, for the daily-average tile. */
export const RANGE_BUCKET_DAYS: Record<AiUsageRange, number> = {
  day: 1,
  week: 7,
  month: 30,
  year: 365,
};

/** The short name of each month, January first. */
const MONTH_KEYS = [
  "ui.usage.month_jan",
  "ui.usage.month_feb",
  "ui.usage.month_mar",
  "ui.usage.month_apr",
  "ui.usage.month_may",
  "ui.usage.month_jun",
  "ui.usage.month_jul",
  "ui.usage.month_aug",
  "ui.usage.month_sep",
  "ui.usage.month_oct",
  "ui.usage.month_nov",
  "ui.usage.month_dec",
];

/** Column headings for the month calendar, in the order the weeks run. */
const WEEKDAY_KEYS = [
  "ui.usage.weekday_su",
  "ui.usage.weekday_mo",
  "ui.usage.weekday_tu",
  "ui.usage.weekday_we",
  "ui.usage.weekday_th",
  "ui.usage.weekday_fr",
  "ui.usage.weekday_sa",
];

/** One month by its index, January being 0. */
export function monthLabel(month: number): string {
  const key = MONTH_KEYS[month];
  return key === undefined ? "" : t(key);
}

/** The seven weekday headings, Sunday first. */
export function weekdayLabels(): string[] {
  return WEEKDAY_KEYS.map((key) => t(key));
}

const WEEKDAY_ROWS = 7;
const HEAT_LEVELS = 4;

/** A ratio in [0, 1], or null when the denominator is zero. */
export function shareOf(numerator: number, denominator: number): number | null {
  if (!Number.isFinite(denominator) || denominator <= 0) {
    return null;
  }
  return Math.min(1, Math.max(0, numerator / denominator));
}

/** Format a share as `99.6%`, or an em dash for a null share. */
export function formatShare(share: number | null): string {
  if (share === null) {
    return "—";
  }
  return `${(share * 100).toFixed(1)}%`;
}

/** Tokens a set of counters served: input plus output. */
export function tokensOf(counters: AiUsageCounters): number {
  return counters.input_tokens + counters.output_tokens;
}

/** The fraction of requests that succeeded, null with no requests. */
export function successShareOf(counters: {
  requests: number;
  failed: number;
}): number | null {
  return shareOf(counters.requests - counters.failed, counters.requests);
}

/**
 * The fraction of prompt tokens answered from cache, null with none.
 *
 * `input_tokens` is the vendor's cache-inclusive input total, so the cache
 * reads are a share of it, not an addition to it.
 */
export function cacheShareOf(counters: AiUsageCounters): number | null {
  return shareOf(counters.cache_read_tokens, counters.input_tokens);
}

/** The sign each currency's amounts read with. */
const CURRENCY_SIGNS: Record<string, string> = { USD: "$", CNY: "¥" };
/** The order amounts of two currencies are joined in. */
const CURRENCY_ORDER = ["USD", "CNY"];
/** An amount's unit in the counters, a millionth of its currency. */
const AMOUNT_UNITS = 1_000_000;
/** The least amount a bill names. */
const AMOUNT_LEAST = 0.01;

/**
 * Format amounts in millionths as `$3.10 + ¥12.40`, USD first.
 *
 * An amount above 0 and under a cent reads `<$0.01`, and 0 reads `$0`. Two
 * currencies are never added.
 *
 * Args:
 *   amounts: Millionths by currency.
 *
 * Returns:
 *   The amounts joined by ` + `, or an empty string while it holds none.
 */
export function formatAmounts(amounts: AiUsageAmounts | undefined): string {
  return Object.entries(amounts ?? {})
    .filter(([, value]) => value >= 0)
    .sort(([a], [b]) => currencyRank(a) - currencyRank(b) || a.localeCompare(b))
    .map(([currency, value]) => formatAmount(currency, value / AMOUNT_UNITS))
    .join(" + ");
}

function formatAmount(currency: string, amount: number): string {
  const sign = CURRENCY_SIGNS[currency] ?? `${currency} `;
  if (amount === 0) {
    return `${sign}0`;
  }
  return amount < AMOUNT_LEAST
    ? `<${sign}${AMOUNT_LEAST.toFixed(2)}`
    : `${sign}${amount.toFixed(2)}`;
}

/** The two amounts a set of counters holds. */
export interface AiCostAmounts {
  cost?: AiUsageAmounts;
  api_value?: AiUsageAmounts;
}

/** The equivalent cost: the cost plus the API value, per currency. */
export function equivalentCostOf(amounts: AiCostAmounts): AiUsageAmounts {
  const total: AiUsageAmounts = { ...(amounts.cost ?? {}) };
  for (const [currency, value] of Object.entries(amounts.api_value ?? {})) {
    total[currency] = (total[currency] ?? 0) + value;
  }
  return total;
}

/** The actual cost: the cost, and 0 in each currency only the API value
 * holds. */
export function actualCostOf(amounts: AiCostAmounts): AiUsageAmounts {
  const actual: AiUsageAmounts = { ...(amounts.cost ?? {}) };
  for (const currency of Object.keys(amounts.api_value ?? {})) {
    actual[currency] = actual[currency] ?? 0;
  }
  return actual;
}

/**
 * Compare two rows' amounts for a sort, the higher first.
 *
 * With a rate, each row's CNY counts as USD. Without one the USD amounts are
 * compared first and the CNY ones decide a tie. A row with no amount comes
 * last.
 *
 * Args:
 *   a: The one row's millionths by currency.
 *   b: The other row's.
 *   cnyPerUsd: How many CNY one USD is; null for no rate.
 */
export function compareAmounts(
  a: AiUsageAmounts,
  b: AiUsageAmounts,
  cnyPerUsd: number | null,
): number {
  const hasA = Object.keys(a).length > 0;
  const hasB = Object.keys(b).length > 0;
  if (hasA !== hasB) {
    return hasA ? -1 : 1;
  }
  if (cnyPerUsd !== null) {
    return usdOf(b, cnyPerUsd) - usdOf(a, cnyPerUsd);
  }
  for (const currency of CURRENCY_ORDER) {
    const difference = (b[currency] ?? 0) - (a[currency] ?? 0);
    if (difference !== 0) {
      return difference;
    }
  }
  return 0;
}

function usdOf(amounts: AiUsageAmounts, cnyPerUsd: number): number {
  return (amounts.USD ?? 0) + (amounts.CNY ?? 0) / cnyPerUsd;
}

function currencyRank(currency: string): number {
  const rank = CURRENCY_ORDER.indexOf(currency);
  return rank < 0 ? CURRENCY_ORDER.length : rank;
}

/**
 * Parse a series bucket into a local Date.
 *
 * Daily buckets are calendar dates (`YYYY-MM-DD`) and stay on the day they
 * name; parsing them as UTC would shift them across midnight for viewers
 * west of it. Hourly buckets are instants and convert to local time.
 */
export function parseBucket(bucket: string): Date | null {
  const dateOnly = /^(\d{4})-(\d{2})-(\d{2})$/.exec(bucket);
  if (dateOnly !== null) {
    return new Date(
      Number(dateOnly[1]),
      Number(dateOnly[2]) - 1,
      Number(dateOnly[3]),
    );
  }
  const parsed = Date.parse(bucket);
  return Number.isNaN(parsed) ? null : new Date(parsed);
}

/** Label a bucket for a cell tooltip or an axis: `14:00` or `Sep 3`. */
export function formatBucketLabel(bucket: string, range: AiUsageRange): string {
  const date = parseBucket(bucket);
  if (date === null) {
    return bucket;
  }
  if (range === "day") {
    return t("ui.usage.bucket_hour", {
      hour: String(date.getHours()).padStart(2, "0"),
    });
  }
  return t("ui.usage.bucket_day", {
    month: monthLabel(date.getMonth()),
    day: date.getDate(),
  });
}

/** Intensity step 0–4 for a heat cell, 0 meaning no activity. */
export function toHeatLevel(value: number, highest: number): number {
  if (value <= 0 || highest <= 0) {
    return 0;
  }
  return Math.max(1, Math.ceil((value / highest) * HEAT_LEVELS));
}

/**
 * Group daily buckets into weekday-aligned groups of seven.
 *
 * A group runs Sunday to Saturday; the first and last carry nulls where the
 * range does not cover the whole week. The year grid draws a group as a
 * column and the month calendar as a row, so both read the same weekdays.
 * Hourly buckets never come here — the day range renders as a single row.
 */
export function toWeekGroups(
  series: AiUsageBucket[],
): (AiUsageBucket | null)[][] {
  const groups: (AiUsageBucket | null)[][] = [];
  let group: (AiUsageBucket | null)[] = [];

  for (const point of series) {
    const weekday = parseBucket(point.bucket)?.getDay() ?? 0;
    if (group.length === 0) {
      group = new Array<AiUsageBucket | null>(weekday).fill(null);
    }
    group.push(point);
    if (group.length === WEEKDAY_ROWS) {
      groups.push(group);
      group = [];
    }
  }
  if (group.length > 0) {
    while (group.length < WEEKDAY_ROWS) {
      group.push(null);
    }
    groups.push(group);
  }
  return groups;
}

export type AiHealthState = "healthy" | "degraded" | "quiet";

/** A provider's last-5h window, summed; the table words each state. */
export interface AiHealthReading {
  state: AiHealthState;
  requests: number;
  failed: number;
}

/** Sum the last-5h health window into one state. */
export function readHealth(health: AiUsageHealthBucket[]): AiHealthReading {
  let requests = 0;
  let failed = 0;
  for (const slot of health) {
    requests += slot.requests;
    failed += slot.failed;
  }
  const state: AiHealthState =
    requests === 0 ? "quiet" : failed === 0 ? "healthy" : "degraded";
  return { state, requests, failed };
}
