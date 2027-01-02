import { useEffect, useId, useState } from "react";

import { AiTestResults } from "./ai_test_results";
import { ErrorPanel } from "./error_panel";
import { Icon } from "./icon";
import { Meter } from "./meter";
import { Picker } from "./picker";
import {
  testModels,
  testSourceDetail,
  testSources,
  testSourceTitle,
} from "../ai_test_sources";
import { apiPost, describeCode, describeError } from "../api_client";
import { codeParams } from "../code_params";
import { formatCompact } from "../format_compact";
import { t, useLanguage } from "../i18n";
import { useApiResource } from "../use_api_resource";
import { HUB_EVENT_AI_USAGE, HUB_EVENT_CONFIG } from "../use_hub_events";
import { usePolledResource } from "../use_polled_resource";
import type {
  AiModelResponse,
  AiTestKind,
  AiTestResultRemove,
  AiTestRun,
  AiTestStart,
  AiTestView,
} from "../api_types";

import "./ai_test_panel.css";

/**
 * The Test panel of the AI page: a served model and a source that serves
 * it, what to measure, and **Start**. While a test runs its progress and
 * **Cancel** stand in the foot, and a first request that fails shows its
 * reason there. The stored results are under it, newest first.
 */

const TEST_PATH = "/hub/ai/test";
const MODEL_PATH = "/hub/ai/model";
/** How often the view is read while a test runs, and otherwise. */
const BUSY_POLL_INTERVAL_MS = 1000;
const IDLE_POLL_INTERVAL_MS = 5000;
/** What moves the served names and their sources. */
const MODEL_INVALIDATE_ON = [
  { type: HUB_EVENT_AI_USAGE },
  { type: HUB_EVENT_CONFIG },
];

/** The kinds in the page's order. */
const KINDS: AiTestKind[] = ["speed", "tool_calls", "parallel"];

/** The kind an engine alone has. */
const KIND_PARALLEL: AiTestKind = "parallel";

/** The word of each step of a test. */
const STEP_KEYS: Record<AiTestRun["step"], string> = {
  request: "ui.ai_test.step_request",
  speed: "ui.ai_test.kind_speed",
  tool_calls: "ui.ai_test.kind_tool_calls",
  parallel: "ui.ai_test.kind_parallel",
};

export function AiTestPanel() {
  // Redrawn when the panel's language changes.
  useLanguage();
  const kindsLabelId = useId();
  const [isRunning, setIsRunning] = useState(false);
  const resource = usePolledResource<AiTestView>(
    TEST_PATH,
    isRunning ? BUSY_POLL_INTERVAL_MS : IDLE_POLL_INTERVAL_MS,
  );
  const served = useApiResource<AiModelResponse>(MODEL_PATH, {
    invalidateOn: MODEL_INVALIDATE_ON,
  });
  const [pickedModel, setPickedModel] = useState<string | null>(null);
  const [pickedSource, setPickedSource] = useState<string | null>(null);
  const [picks, setPicks] = useState<AiTestKind[]>(KINDS);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const view = resource.data;

  useEffect(() => {
    setIsRunning(view !== null && view.run !== null);
  }, [view]);

  const press = async (
    path: string,
    body?: AiTestStart | AiTestResultRemove,
  ) => {
    setIsBusy(true);
    setError(null);
    try {
      resource.setData(await apiPost<AiTestView>(`${TEST_PATH}/${path}`, body));
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  const title = (
    <div className="settings_group_title">
      <h2>{t("ui.ai_test.title")}</h2>
    </div>
  );

  if (view === null) {
    return (
      <section className="settings_group">
        {title}
        {resource.error !== null ? (
          <ErrorPanel message={resource.error} onRetry={resource.reload} />
        ) : (
          <div className="skeleton" style={{ height: 160 }} />
        )}
      </section>
    );
  }

  const run = view.run;
  const models = served.data === null ? [] : testModels(served.data);
  const model =
    run?.model ??
    (pickedModel !== null && models.includes(pickedModel) ? pickedModel : null);
  const sources =
    served.data === null || model === null
      ? []
      : testSources(served.data, model);
  const source =
    run?.source ??
    sources.find((entry) => entry.id === pickedSource) ??
    (sources.length === 1 ? (sources[0] ?? null) : null);
  const sourceOptions =
    run !== null && !sources.some((entry) => entry.id === run.source.id)
      ? [run.source]
      : sources;
  const offered = KINDS.filter(
    (kind) =>
      kind !== KIND_PARALLEL || source === null || source.origin === "engine",
  );
  const kinds = run?.kinds ?? offered.filter((kind) => picks.includes(kind));
  const tokens = kinds.reduce(
    (sum, kind) => sum + view.token_estimates[kind],
    0,
  );
  const isLocked = run !== null || isBusy;

  return (
    <section className="settings_group">
      {title}
      <div className="ai_test_fields">
        <Picker
          options={models.map((name) => ({ id: name, name }))}
          value={model}
          onChange={(name) => {
            setPickedModel(name);
            setPickedSource(null);
          }}
          label={t("ui.ai_test.model")}
          placeholder={t("ui.ai_test.choose_model")}
          emptyText={t("ui.ai.context_empty")}
          isDisabled={isLocked}
        />
        <Picker
          options={sourceOptions.map((entry) => ({
            id: entry.id,
            name: testSourceTitle(entry),
            detail: testSourceDetail(entry),
          }))}
          value={source?.id ?? null}
          onChange={setPickedSource}
          label={t("ui.ai_test.source")}
          placeholder={t("ui.ai_test.choose_source")}
          isDisabled={isLocked || model === null}
        />
        <div className="field" role="group" aria-labelledby={kindsLabelId}>
          <span className="field_label" id={kindsLabelId}>
            {t("ui.ai_test.kinds")}
          </span>
          <div className="ai_test_kinds">
            {offered.map((kind) => (
              <label key={kind} className="ai_test_kind">
                <input
                  type="checkbox"
                  checked={kinds.includes(kind)}
                  disabled={isLocked}
                  onChange={(event) => {
                    setPicks(
                      event.target.checked
                        ? [...picks, kind]
                        : picks.filter((entry) => entry !== kind),
                    );
                  }}
                />
                <span>{t(STEP_KEYS[kind])}</span>
              </label>
            ))}
          </div>
        </div>
      </div>

      {(error !== null || view.failure !== null) && run === null && (
        <div className="notice notice--error">
          <Icon name="alert" size={15} />
          <div className="notice_body">
            {error === null && view.failure !== null ? (
              <>
                <span className="ai_test_failed">
                  {[
                    view.failure.model,
                    testSourceTitle(view.failure.source),
                    testSourceDetail(view.failure.source),
                  ]
                    .filter((part) => part !== "")
                    .join(" · ")}
                </span>
                <span className="ai_test_reason">
                  {describeCode({
                    code: view.failure.code,
                    params: codeParams(view.failure.params),
                  })}
                </span>
              </>
            ) : (
              error
            )}
          </div>
        </div>
      )}

      <div className="ai_test_foot">
        <div
          className="ai_test_progress"
          role={run === null ? undefined : "status"}
        >
          <span className="ai_test_progress_words">
            {run !== null && (
              <span>
                {run.total > 1
                  ? t("ui.ai_test.step_progress", {
                      step: t(STEP_KEYS[run.step]),
                      done: run.done,
                      total: run.total,
                    })
                  : t(STEP_KEYS[run.step])}
              </span>
            )}
            <span className="faint">
              {run === null
                ? t("ui.ai_test.tokens", { count: formatCompact(tokens) })
                : t("ui.ai_test.tokens_used", {
                    used: formatCompact(run.used_tokens),
                    count: formatCompact(tokens),
                  })}
            </span>
          </span>
          <Meter percent={run === null ? 0 : 100 * run.share} tone="accent" />
        </div>
        {run === null ? (
          <button
            type="button"
            className="button button--primary"
            disabled={
              isBusy || model === null || source === null || kinds.length === 0
            }
            onClick={() => {
              if (model !== null && source !== null) {
                void press("start", { model, source_id: source.id, kinds });
              }
            }}
          >
            {t("ui.ai_test.start")}
          </button>
        ) : (
          <button
            type="button"
            className="button"
            disabled={isBusy}
            onClick={() => void press("stop")}
          >
            {t("ui.ai_test.cancel")}
          </button>
        )}
      </div>

      <AiTestResults
        results={view.results}
        isDisabled={isBusy}
        onRemove={(ids) => void press("result/remove", { result_ids: ids })}
      />
    </section>
  );
}
