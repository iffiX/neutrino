import { Fragment, useState } from "react";

import { Icon } from "./icon";
import { Picker } from "./picker";
import { testSourceDetail, testSourceTitle } from "../ai_test_sources";
import {
  expertLabel,
  expertUnit,
  expertValueText,
} from "../engine_expert_words";
import { formatTimeAgo } from "../format_duration";
import { t, useLanguage } from "../i18n";
import { useConfirm } from "../use_confirm";
import type { AiTestParallel, AiTestResult, AiTestSetting } from "../api_types";

import "./ai_test_results.css";

/**
 * The results of the Test panel, newest first, in pages. A row of an engine
 * opens to the settings the engine had, and a setting that differs from the
 * earlier test of the same model and source shows both values. Its table
 * and its foot are drawn as the usage tables' (`ai_page.css`). The parallel
 * number is the largest round's, and its title lists every round.
 */

const PAGE_SIZES = [10, 25, 50];
/** The table's columns, each of a set width; the model and the source share
 * what the others leave. */
const COLUMNS = [
  "toggle",
  "time",
  "model",
  "source",
  "first_token",
  "read",
  "write",
  "tool_calls",
  "parallel",
  "remove",
];
/** The word of each idle unload time. */
const KEEP_ALIVE_KEYS: Record<string, string> = {
  "5m": "ui.ollama.keep_alive_5m",
  "30m": "ui.ollama.keep_alive_30m",
  "1h": "ui.ollama.keep_alive_1h",
  "4h": "ui.ollama.keep_alive_4h",
  "-1": "ui.ollama.keep_alive_never",
};
/** Under this rate a number shows one decimal. */
const DECIMAL_RATE_MAX = 100;
/** What stands for a reading the test did not take. */
const NO_READING = "—";

interface AiTestResultsProps {
  results: AiTestResult[];
  isDisabled: boolean;
  onRemove: (ids: string[]) => void;
}

export function AiTestResults({
  results,
  isDisabled,
  onRemove,
}: AiTestResultsProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const [pageSize, setPageSize] = useState(PAGE_SIZES[0] ?? 10);
  const [page, setPage] = useState(0);
  const [openId, setOpenId] = useState<string | null>(null);
  // Deleting takes two clicks on the same button; the first only arms it.
  const [armedId, setArmedId] = useState<string | null>(null);
  const confirm = useConfirm();

  const pageCount = Math.max(1, Math.ceil(results.length / pageSize));
  const currentPage = Math.min(page, pageCount - 1);
  const first = currentPage * pageSize;

  return (
    <div className="ai_test_results">
      <div className="ai_test_results_head">
        <h3>{t("ui.ai_test.results")}</h3>
        {results.length > 0 && (
          <button
            type="button"
            className="button button--ghost button--small button--danger"
            disabled={isDisabled}
            onClick={() => {
              confirm.ask({
                title: t("ui.ai_test.remove_all_title"),
                body: t("ui.ai_test.remove_all_body", {
                  count: results.length,
                }),
                confirmLabel: t("ui.ai_test.remove_all"),
                onConfirm: () => {
                  onRemove(results.map((result) => result.id));
                },
              });
            }}
          >
            {t("ui.ai_test.remove_all")}
          </button>
        )}
      </div>

      {results.length === 0 ? (
        <div className="placeholder">
          <span>{t("ui.ai_test.results_empty")}</span>
        </div>
      ) : (
        <>
          <div className="usage_table_scroll ai_test_scroll">
            <table className="usage_table ai_test_table">
              <colgroup>
                {COLUMNS.map((column) => (
                  <col key={column} className={`ai_test_col--${column}`} />
                ))}
              </colgroup>
              <thead>
                <tr>
                  <th aria-hidden="true" />
                  <th>{t("ui.ai_test.col_time")}</th>
                  <th>{t("ui.ai_test.model")}</th>
                  <th>{t("ui.ai_test.source")}</th>
                  <th className="num">{t("ui.ai_test.col_first_token")}</th>
                  <th className="num">{t("ui.ai_test.col_read")}</th>
                  <th className="num">{t("ui.ai_test.col_write")}</th>
                  <th className="num">{t("ui.ai_test.kind_tool_calls")}</th>
                  <th className="num">{t("ui.ai_test.kind_parallel")}</th>
                  <th aria-hidden="true" />
                </tr>
              </thead>
              <tbody>
                {results
                  .slice(first, first + pageSize)
                  .map((result, offset) => (
                    <Fragment key={result.id}>
                      <ResultRow
                        result={result}
                        isOpen={openId === result.id}
                        isArmed={armedId === result.id}
                        isDisabled={isDisabled}
                        onToggle={() => {
                          setOpenId(openId === result.id ? null : result.id);
                        }}
                        onRemove={() => {
                          if (armedId !== result.id) {
                            setArmedId(result.id);
                            return;
                          }
                          setArmedId(null);
                          onRemove([result.id]);
                        }}
                        onDisarm={() => {
                          setArmedId(null);
                        }}
                      />
                      {openId === result.id && result.settings.length > 0 && (
                        <tr className="ai_test_open">
                          <td colSpan={COLUMNS.length}>
                            <ResultSettings
                              settings={result.settings}
                              earlier={
                                earlierResult(results, first + offset)
                                  ?.settings ?? []
                              }
                            />
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  ))}
              </tbody>
            </table>
          </div>

          <div className="usage_table_foot">
            <div className="usage_table_control">
              <span className="faint">{t("ui.usage.size")}</span>
              <Picker
                options={PAGE_SIZES.map((option) => ({
                  id: String(option),
                  name: String(option),
                }))}
                value={String(pageSize)}
                onChange={(id) => {
                  setPageSize(Number(id));
                  setPage(0);
                }}
                label={t("ui.usage.size")}
                isLabelHidden
              />
            </div>
            <div className="usage_table_pager">
              <button
                type="button"
                className="button button--ghost button--small"
                disabled={currentPage === 0}
                onClick={() => {
                  setPage(currentPage - 1);
                }}
              >
                {t("ui.usage.previous")}
              </button>
              <span className="mono muted">
                {currentPage + 1}/{pageCount}
              </span>
              <button
                type="button"
                className="button button--ghost button--small"
                disabled={currentPage >= pageCount - 1}
                onClick={() => {
                  setPage(currentPage + 1);
                }}
              >
                {t("ui.usage.next")}
              </button>
            </div>
          </div>
        </>
      )}
      {confirm.modal}
    </div>
  );
}

interface ResultRowProps {
  result: AiTestResult;
  isOpen: boolean;
  isArmed: boolean;
  isDisabled: boolean;
  onToggle: () => void;
  onRemove: () => void;
  onDisarm: () => void;
}

/** One result: when, what and where, and its readings; a reading its test
 * did not take is a faint dash. */
function ResultRow({
  result,
  isOpen,
  isArmed,
  isDisabled,
  onToggle,
  onRemove,
  onDisarm,
}: ResultRowProps) {
  const title = testSourceTitle(result.source);
  const detail = testSourceDetail(result.source);
  const largest = result.parallel.at(-1);
  return (
    <tr>
      <td className="ai_test_toggle">
        {result.settings.length > 0 && (
          <button
            type="button"
            className="button button--ghost button--small"
            aria-label={t("ui.ai_test.settings")}
            aria-expanded={isOpen}
            onClick={onToggle}
          >
            <Icon name={isOpen ? "chevron_down" : "chevron_right"} size={13} />
          </button>
        )}
      </td>
      <td>
        <span
          className="ai_test_time"
          title={new Date(result.ended_at).toLocaleString()}
        >
          {formatTimeAgo(result.ended_at)}
        </span>
      </td>
      <td>
        <div className="usage_name mono ai_test_cut" title={result.model}>
          {result.model}
        </div>
      </td>
      <td>
        <div className="ai_test_cut" title={title}>
          {title}
        </div>
        {detail !== "" && (
          <div className="ai_test_note ai_test_cut faint" title={detail}>
            {detail}
          </div>
        )}
      </td>
      <td className="num mono">
        {result.first_token_s === null ? (
          <NoReading />
        ) : (
          t("ui.ai_test.seconds", { count: result.first_token_s.toFixed(1) })
        )}
      </td>
      <td className="num mono">
        <Rate value={result.read_per_s} />
      </td>
      <td className="num mono">
        <Rate value={result.write_per_s} />
      </td>
      <td className="num mono">
        {result.tool_calls === null ? (
          <NoReading />
        ) : (
          `${result.tool_calls.right}/${result.tool_calls.total}`
        )}
      </td>
      <td className="num">
        {largest === undefined ? (
          <NoReading />
        ) : (
          <div title={result.parallel.map(roundText).join("\n")}>
            <div className="mono">
              <Rate value={largest.write_per_s} />
            </div>
            <div className="ai_test_note faint">
              {t("ui.ai_test.parallel_agents", { count: largest.agents })}
            </div>
          </div>
        )}
      </td>
      <td className="ai_test_remove">
        <button
          type="button"
          className={`button button--small ${
            isArmed ? "button--danger" : "button--ghost"
          }`}
          disabled={isDisabled}
          onClick={onRemove}
          onBlur={onDisarm}
        >
          {t("ui.ai_test.remove")}
        </button>
      </td>
    </tr>
  );
}

/** A reading the test did not take. */
function NoReading() {
  return <span className="mono faint">{NO_READING}</span>;
}

/** A rate in its cell. */
function Rate({ value }: { value: number | null }) {
  return value === null ? <NoReading /> : rateText(value);
}

interface ResultSettingsProps {
  settings: AiTestSetting[];
  /** The settings of the earlier test of the same model and source; empty
   * without one. */
  earlier: AiTestSetting[];
}

/** The settings an engine had, a changed one with its earlier value in
 * front. */
function ResultSettings({ settings, earlier }: ResultSettingsProps) {
  return (
    <dl className="ai_test_settings">
      {settings.map((setting) => {
        const before = earlier.find((entry) => entry.name === setting.name);
        const isChanged =
          before !== undefined && before.value !== setting.value;
        return (
          <div
            key={setting.name}
            className={isChanged ? "ai_test_setting--changed" : undefined}
          >
            <dt>
              {settingLabel(setting)}
              {setting.parameter !== "" && (
                <span className="mono ai_test_parameter">
                  {" "}
                  ({setting.parameter})
                </span>
              )}
            </dt>
            <dd className="mono">
              {isChanged && (
                <span className="ai_test_was">{settingText(before)} → </span>
              )}
              {settingText(setting)}
            </dd>
          </div>
        );
      })}
    </dl>
  );
}

/** What a setting is called. */
function settingLabel({ name }: AiTestSetting): string {
  switch (name) {
    case "version":
      return t("ui.ai_test.version");
    case "keep_alive":
      return t("ui.ollama.keep_alive");
    case "context_length":
      return t("ui.ollama.context_length");
    case "answers":
      return t("ui.ollama.answers");
    case "agents":
      return t("ui.engine.agents");
    case "gpus":
      return t("ui.ollama.gpus");
    case "extra_parameters":
      return t("ui.engine.extra_parameters");
    default:
      return expertLabel(name);
  }
}

/** A setting's value with its unit; a dash for an empty one. */
function settingText({ name, value }: AiTestSetting): string {
  switch (name) {
    case "keep_alive":
      return t(KEEP_ALIVE_KEYS[value] ?? String(value));
    case "version":
    case "context_length":
    case "answers":
    case "agents":
    case "gpus":
    case "extra_parameters":
      return value === "" ? "—" : String(value);
    default:
      return [expertValueText(value), value === 0 ? "" : expertUnit(name)]
        .join(" ")
        .trim();
  }
}

/** The newest earlier result of the same model and source. */
function earlierResult(
  results: AiTestResult[],
  index: number,
): AiTestResult | undefined {
  const result = results[index];
  return results
    .slice(index + 1)
    .find(
      (entry) =>
        entry.model === result?.model && entry.source.id === result.source.id,
    );
}

/** A round of the parallel test on one line. */
function roundText({ agents, write_per_s }: AiTestParallel): string {
  const count = t("ui.ai_test.parallel_agents", { count: agents });
  return `${count}: ${write_per_s === null ? NO_READING : rateText(write_per_s)}`;
}

/** A rate in tokens per second. */
function rateText(rate: number): string {
  return rate < DECIMAL_RATE_MAX ? rate.toFixed(1) : String(Math.round(rate));
}
