import { Picker } from "./picker";
import { AI_USAGE_SORT_LABEL_KEYS } from "../ai_usage_sort";
import { t, useLanguage } from "../i18n";
import type { AiUsageSortKey } from "../ai_usage_sort";

/**
 * The foot of a list of usage: its sort, its page size and its pages. Styles
 * live in ai_page.css beside the page.
 */

interface UsageTableFootProps {
  sortKeys: AiUsageSortKey[];
  sortKey: AiUsageSortKey;
  onSort: (key: AiUsageSortKey) => void;
  pageSizes: number[];
  pageSize: number;
  onPageSize: (size: number) => void;
  /** The page shown, the first being 0. */
  page: number;
  pageCount: number;
  onPage: (page: number) => void;
}

export function UsageTableFoot({
  sortKeys,
  sortKey,
  onSort,
  pageSizes,
  pageSize,
  onPageSize,
  page,
  pageCount,
  onPage,
}: UsageTableFootProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  return (
    <div className="usage_table_foot">
      <div className="usage_table_control">
        <span className="faint">{t("ui.usage.sort")}</span>
        <Picker
          className="usage_table_sort"
          options={sortKeys.map((option) => ({
            id: option,
            name: t(AI_USAGE_SORT_LABEL_KEYS[option]),
          }))}
          value={sortKey}
          onChange={(id) => {
            onSort(id as AiUsageSortKey);
          }}
          label={t("ui.usage.sort")}
          isLabelHidden
        />
      </div>
      <div className="usage_table_control">
        <span className="faint">{t("ui.usage.size")}</span>
        <Picker
          options={pageSizes.map((option) => ({
            id: String(option),
            name: String(option),
          }))}
          value={String(pageSize)}
          onChange={(id) => {
            onPageSize(Number(id));
          }}
          label={t("ui.usage.size")}
          isLabelHidden
        />
      </div>
      <div className="usage_table_pager">
        <button
          type="button"
          className="button button--ghost button--small"
          disabled={page === 0}
          onClick={() => {
            onPage(page - 1);
          }}
        >
          {t("ui.usage.previous")}
        </button>
        <span className="mono muted">
          {page + 1}/{pageCount}
        </span>
        <button
          type="button"
          className="button button--ghost button--small"
          disabled={page >= pageCount - 1}
          onClick={() => {
            onPage(page + 1);
          }}
        >
          {t("ui.usage.next")}
        </button>
      </div>
    </div>
  );
}
