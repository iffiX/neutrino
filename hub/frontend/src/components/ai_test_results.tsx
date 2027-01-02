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
import type { AiTestEngineSettings, AiTestResult } from "../api_types";

import "./ai_test_results.css";

/**
 * The results of the Test panel, newest first, in pages. A row of an engine
 * opens to the settings the engine had, and a setting that differs from the
 * earlier test of the same model and source shows both values. Its table
 * and its foot are drawn as the usage tables' (`ai_page.css`).
 */

const PAGE_SIZES = [10, 25, 50];
const COLUMN_COUNT = 10;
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
                      {openId === result.id && result.settings !== null && (
                        <tr className="ai_test_open">
                          <td colSpan={COLUMN_COUNT}>
                            <ResultSettings
                              settings={result.settings}
                              earlier={
                                earlierResult(results, first + offset)
                                  ?.settings ?? null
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
 * did not take is empty. */
function ResultRow({
  result,
  isOpen,
  isArmed,
  isDisabled,
  onToggle,
  onRemove,
  onDisarm,
}: ResultRowProps) {
  const detail = testSourceDetail(result.source);
  return (
    <tr>
      <td className="ai_test_toggle">
        {result.settings !== null && (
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
        {result.has_other_requests && (
          <span
            className="badge badge--warn"
            title={t("ui.ai_test.other_requests_title")}
          >
            {t("ui.ai_test.other_requests")}
          </span>
        )}
      </td>
      <td>
        <span className="usage_name mono">{result.model}</span>
      </td>
      <td>
        <div>{testSourceTitle(result.source)}</div>
        {detail !== "" && <div className="ai_test_note faint">{detail}</div>}
      </td>
      <td className="num mono">
        {result.first_token_s === null
          ? ""
          : t("ui.ai_test.seconds", {
              count: result.first_token_s.toFixed(1),
            })}
      </td>
      <td className="num mono">{rateText(result.read_per_s)}</td>
      <td className="num mono">{rateText(result.write_per_s)}</td>
      <td className="num mono">
        {result.tool_calls !== null &&
          `${result.tool_calls.right}/${result.tool_calls.total}`}
      </td>
      <td className="num">
        {result.parallel !== null && (
          <>
            <div className="mono">{rateText(result.parallel.write_per_s)}</div>
            <div className="ai_test_note faint">
              {t("ui.ai_test.parallel_agents", {
                count: result.parallel.agents,
              })}
            </div>
          </>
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

interface ResultSettingsProps {
  settings: AiTestEngineSettings;
  /** The settings of the earlier test of the same model and source; null
   * without one. */
  earlier: AiTestEngineSettings | null;
}

/** The settings an engine had, a changed one with its earlier value in
 * front. */
function ResultSettings({ settings, earlier }: ResultSettingsProps) {
  const before = new Map(
    earlier === null
      ? []
      : settingLines(earlier).map((line) => [line.label, line.value]),
  );
  return (
    <dl className="ai_test_settings">
      {settingLines(settings).map((line) => {
        const was = before.get(line.label);
        const isChanged = was !== undefined && was !== line.value;
        return (
          <div
            key={line.label}
            className={isChanged ? "ai_test_setting--changed" : undefined}
          >
            <dt>
              {line.label}
              {line.parameter !== undefined && (
                <span className="mono ai_test_parameter">
                  {" "}
                  ({line.parameter})
                </span>
              )}
            </dt>
            <dd className="mono">
              {isChanged && (
                <span className="ai_test_was">{was === "" ? "—" : was} → </span>
              )}
              {line.value === "" ? "—" : line.value}
            </dd>
          </div>
        );
      })}
    </dl>
  );
}

/** A setting of a test: its label, the engine's parameter of an expert one,
 * and its value. */
interface SettingLine {
  label: string;
  parameter?: string;
  value: string;
}

/** Every setting of a test, in the page's order. */
function settingLines(settings: AiTestEngineSettings): SettingLine[] {
  const lines: SettingLine[] = [
    { label: t("ui.ai_test.version"), value: settings.version },
    {
      label: t("ui.ollama.keep_alive"),
      value: t(KEEP_ALIVE_KEYS[settings.keep_alive] ?? settings.keep_alive),
    },
    {
      label: t("ui.ollama.context_length"),
      value: String(settings.context_length),
    },
  ];
  if (settings.agents !== null) {
    lines.push({
      label: t("ui.engine.agents"),
      value: String(settings.agents),
    });
  }
  lines.push({ label: t("ui.ollama.gpus"), value: settings.gpus.join(", ") });
  for (const setting of settings.expert) {
    lines.push({
      label: expertLabel(setting.name),
      parameter: setting.parameter,
      value: [
        expertValueText(setting.value),
        setting.value === 0 ? "" : expertUnit(setting.name),
      ]
        .join(" ")
        .trim(),
    });
  }
  if (settings.agents !== null) {
    lines.push({
      label: t("ui.engine.extra_parameters"),
      value: settings.extra_parameters,
    });
  }
  return lines;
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

/** A rate in tokens per second; empty for a reading not taken. */
function rateText(rate: number | null): string {
  if (rate === null) {
    return "";
  }
  return rate < DECIMAL_RATE_MAX ? rate.toFixed(1) : String(Math.round(rate));
}
