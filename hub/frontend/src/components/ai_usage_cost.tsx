import { actualCostOf, equivalentCostOf, formatAmounts } from "../ai_usage";
import { t, useLanguage } from "../i18n";
import type { AiUsageCounters } from "../api_types";

/**
 * An **Actual cost** or **Equivalent cost** cell of a usage table: the
 * row's amount of that kind, and the no-price word for a row of unpriced
 * requests alone. Styles live in ai_page.css beside the page.
 */

/** Which of a row's two amounts a cell holds. */
export type AiCostKind = "actual" | "equivalent";

interface AiUsageCostProps {
  counters: AiUsageCounters;
  kind: AiCostKind;
}

export function AiUsageCost({ counters, kind }: AiUsageCostProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const amount = formatAmounts(
    kind === "actual" ? actualCostOf(counters) : equivalentCostOf(counters),
  );
  const hasUnpriced = counters.unpriced_requests > 0;

  if (amount === "") {
    return hasUnpriced ? (
      <span className="usage_cost_note faint">{t("ui.usage.no_price")}</span>
    ) : null;
  }
  return (
    <span
      className="usage_cost mono"
      title={
        hasUnpriced
          ? t("ui.usage.unpriced_requests", {
              count: counters.unpriced_requests,
            })
          : undefined
      }
    >
      {amount}
    </span>
  );
}
