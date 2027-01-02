import { useId, useState } from "react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { DialogFrame } from "./dialog_frame";
import { ErrorPanel } from "./error_panel";
import { Icon } from "./icon";
import { Picker } from "./picker";
import { Spinner } from "./spinner";
import { UsageTableFoot } from "./usage_table_foot";
import { providerLabel } from "../ai_provider_labels";
import { AiUsageCost } from "./ai_usage_cost";
import type { AiCostKind } from "./ai_usage_cost";
import {
  actualCostOf,
  equivalentCostOf,
  formatAmounts,
  tokensOf,
} from "../ai_usage";
import { sortedByUsage } from "../ai_usage_sort";
import { apiPost, describeError } from "../api_client";
import { formatCompact } from "../format_compact";
import { t, titleText, useLanguage } from "../i18n";
import { moduleTitle } from "../module_title";
import { useApiResource } from "../use_api_resource";
import { HUB_EVENT_AI_USAGE, HUB_EVENT_CONFIG } from "../use_hub_events";
import type { AiUsageSortKey } from "../ai_usage_sort";
import type {
  AiCloudModelView,
  AiModelDefaultPrice,
  AiModelPrice,
  AiModelResponse,
  AiModelSourceView,
  AiModelUpdate,
  AiEngineModelMachineView,
  AiEngineModelView,
  AiPriceCurrency,
  AiUsageCounters,
  AiUsageRange,
  AiUsageResponse,
} from "../api_types";

import "./ai_models_panel.css";

/**
 * The Models panel of the AI page: one row for each name the gateway
 * serves, sorted and paged, each with where it comes from and the length
 * every machine's AI tools are given for it. A cloud row's Configure opens
 * a dialog with the name's length and its input and output price per million
 * tokens, and its Save writes that one name. Every row shows the name's
 * requests, tokens, actual cost and equivalent cost over the Activity
 * panel's range, and its Details opens a dialog of the same use and each
 * source's use and price. An engine name's length is read-only, and it has
 * no price.
 */

const MODEL_PATH = "/hub/ai/model";
const MODEL_SET_PATH = "/hub/ai/model/set";
const SORT_KEYS: AiUsageSortKey[] = [
  "requests",
  "tokens",
  "actual_cost",
  "equivalent_cost",
  "name",
];
const SORT_START: AiUsageSortKey = "tokens";
const PAGE_SIZES = [5, 10, 20];
const PAGE_SIZE_START = 5;
/** The words of each range the Details dialog's figures cover. */
const RANGE_WORD_KEYS: Record<AiUsageRange, string> = {
  day: "ui.ai.details_range_day",
  week: "ui.ai.details_range_week",
  month: "ui.ai.details_range_month",
  year: "ui.ai.details_range_year",
};
// What moves the lengths and the prices: the gateway's counters or served
// list, and any write under config/.
const MODEL_INVALIDATE_ON = [
  { type: HUB_EVENT_AI_USAGE },
  { type: HUB_EVENT_CONFIG },
];
/** The lengths a person may set. */
const CONTEXT_LENGTH_MIN = 4096;
const CONTEXT_LENGTH_MAX = 10_000_000;
/** The prices a person may set, per million tokens. */
const PRICE_MIN = 0;
const PRICE_MAX = 10_000;
/** A number from 0 with at most 6 decimals. */
const PRICE_PATTERN = /^\d+(\.\d{1,6})?$/;
/** The currency of every default price. */
const DEFAULT_CURRENCY: AiPriceCurrency = "USD";

const CURRENCY_OPTIONS: { id: AiPriceCurrency; labelKey: string }[] = [
  { id: "USD", labelKey: "ui.ai.currency_usd" },
  { id: "CNY", labelKey: "ui.ai.currency_cny" },
];
const CURRENCY_SIGNS: Record<AiPriceCurrency, string> = { USD: "$", CNY: "¥" };

/** A cloud name's typed length and price. */
interface ModelText {
  length: string;
  input: string;
  output: string;
  currency: AiPriceCurrency;
}

/** The length in force for a cloud name: the one set, else the default. */
function lengthOf(row: AiCloudModelView): number {
  return row.context_length ?? row.default_context_length;
}

/** The values in force for a cloud name, as the fields show them. */
function textOfRow(row: AiCloudModelView): ModelText {
  const price = row.price ?? row.default_price;
  return {
    length: String(lengthOf(row)),
    input: price === null ? "" : String(price.input),
    output: price === null ? "" : String(price.output),
    currency: price?.currency ?? DEFAULT_CURRENCY,
  };
}

/** A typed length as a number, or null while it is no whole number in range. */
function parsedLength(text: string): number | null {
  const trimmed = text.trim();
  if (!/^\d+$/.test(trimmed)) {
    return null;
  }
  const length = Number(trimmed);
  return length >= CONTEXT_LENGTH_MIN && length <= CONTEXT_LENGTH_MAX
    ? length
    : null;
}

/** A typed price number, or null while it is no number in range. */
function parsedPrice(text: string): number | null {
  const trimmed = text.trim();
  if (!PRICE_PATTERN.test(trimmed)) {
    return null;
  }
  const price = Number(trimmed);
  return price >= PRICE_MIN && price <= PRICE_MAX ? price : null;
}

/**
 * The price the fields give: a set price, null for no price, or undefined
 * while the fields hold no valid price.
 *
 * Both fields empty are no price on a name with no default alone.
 */
function draftPrice(
  row: AiCloudModelView,
  text: ModelText,
): AiModelPrice | null | undefined {
  if (text.input.trim() === "" && text.output.trim() === "") {
    return row.default_price === null ? null : undefined;
  }
  const input = parsedPrice(text.input);
  const output = parsedPrice(text.output);
  if (input === null || output === null) {
    return undefined;
  }
  return { input, output, currency: text.currency };
}

/** Whether a price is the name's default, in the default's currency. */
function isDefaultPrice(row: AiCloudModelView, price: AiModelPrice): boolean {
  const fallback = row.default_price;
  return (
    fallback !== null &&
    price.input === fallback.input &&
    price.output === fallback.output &&
    price.currency === fallback.currency
  );
}

function isLengthChanged(row: AiCloudModelView, text: ModelText): boolean {
  return text.length.trim() !== String(lengthOf(row));
}

function isPriceChanged(row: AiCloudModelView, text: ModelText): boolean {
  const saved = textOfRow(row);
  return (
    text.input.trim() !== saved.input ||
    text.output.trim() !== saved.output ||
    text.currency !== saved.currency
  );
}

/** A price with its sign: two decimals, or more where it has them. */
function formatPrice(currency: string, value: number): string {
  const cents = value * 100;
  const digits =
    Math.abs(cents - Math.round(cents)) < 1e-9
      ? value.toFixed(2)
      : String(value);
  const sign = CURRENCY_SIGNS[currency as AiPriceCurrency] ?? `${currency} `;
  return `${sign}${digits}`;
}

/** A source's chip: an account's service name, or a provider's name. */
function sourceLabel(source: AiModelSourceView): string {
  return source.origin === "account" ? providerLabel(source.name) : source.name;
}

/** The machine page on the engine's tab, with its panels open. */
function engineSettingsPath(machine: AiEngineModelMachineView): string {
  return `/agents/${encodeURIComponent(machine.device_id)}?module=${machine.module}&configure=1`;
}

/** One machine's engine as a provider's id and a usage upstream name it. */
function engineId(machine: AiEngineModelMachineView): string {
  return `${machine.module}:${machine.device_id}`;
}

/** A served name as the list draws it. */
interface ModelRow {
  model: string;
  isCloud: boolean;
  sources: AiModelSourceView[];
  /** The module of each machine's engine that serves it. */
  engines: string[];
  contextLength: number;
}

function cloudRow(row: AiCloudModelView): ModelRow {
  return {
    model: row.model,
    isCloud: true,
    sources: row.sources,
    engines: [],
    contextLength: lengthOf(row),
  };
}

function engineRow(row: AiEngineModelView): ModelRow {
  return {
    model: row.model,
    isCloud: false,
    sources: row.sources,
    engines: row.machines.map((machine) => machine.module),
    contextLength: row.context_length,
  };
}

interface AiModelsPanelProps {
  /** The range the Activity panel's chips picked. */
  range: AiUsageRange;
  /** The page's usage read of that range; null while it has none. */
  usage: AiUsageResponse | null;
}

export function AiModelsPanel({ range, usage }: AiModelsPanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const resource = useApiResource<AiModelResponse>(MODEL_PATH, {
    invalidateOn: MODEL_INVALIDATE_ON,
  });
  const [configuring, setConfiguring] = useState<string | null>(null);
  const [detailing, setDetailing] = useState<string | null>(null);
  const [sortKey, setSortKey] = useState<AiUsageSortKey>(SORT_START);
  const [pageSize, setPageSize] = useState(PAGE_SIZE_START);
  const [page, setPage] = useState(0);

  const view = resource.data;
  const cloud = view?.cloud ?? [];
  const engine = view?.engine ?? [];
  const configured = cloud.find((row) => row.model === configuring) ?? null;
  const detailedCloud = cloud.find((row) => row.model === detailing) ?? null;
  const detailedEngine = engine.find((row) => row.model === detailing) ?? null;
  const usageOf = (model: string) =>
    usage?.models.find((entry) => entry.model === model);

  const sorted = sortedByUsage(
    [
      ...cloud.map((row) => cloudRow(row)),
      ...engine.map((row) => engineRow(row)),
    ],
    sortKey,
    usage?.cny_per_usd ?? null,
    (row) => ({ name: row.model, counters: usageOf(row.model) }),
  );
  const pageCount = Math.max(1, Math.ceil(sorted.length / pageSize));
  const currentPage = Math.min(page, pageCount - 1);
  const rows = sorted.slice(
    currentPage * pageSize,
    (currentPage + 1) * pageSize,
  );

  const detailsButton = (model: string) => (
    <button
      type="button"
      className="button button--ghost button--small ai_models_details"
      onClick={() => {
        setDetailing(model);
      }}
    >
      {t("ui.ai.model_details")}
    </button>
  );

  return (
    <section className="settings_group ai_models_panel">
      <div className="settings_group_title">
        <h2>{t("ui.ai.models_title")}</h2>
      </div>

      {resource.error !== null && view === null && (
        <ErrorPanel message={resource.error} onRetry={resource.reload} />
      )}

      {view === null && resource.error === null && (
        <div className="skeleton" style={{ height: 160 }} />
      )}

      {view !== null &&
        (cloud.length === 0 && engine.length === 0 ? (
          <div className="placeholder">
            <span>{t("ui.ai.context_empty")}</span>
          </div>
        ) : (
          <div className="ai_models_list">
            <div className="ai_models_head">
              <span>{t("ui.ai.context_col_model")}</span>
              <span>{t("ui.ai.context_col_source")}</span>
              <span className="ai_models_head_number">
                {t("ui.ai.context_col_tokens")}
              </span>
              <span className="ai_models_head_number">
                {t("ui.usage.header_requests")}
              </span>
              <span className="ai_models_head_number">
                {t("ui.usage.header_tokens")}
              </span>
              <span className="ai_models_head_number">
                {t("ui.usage.header_cost")}
              </span>
              <span className="ai_models_head_number">
                {t("ui.usage.header_equivalent_cost")}
              </span>
            </div>
            {rows.map((row) => (
              <div key={row.model} className="ai_models_row">
                <span className="ai_models_model mono" title={row.model}>
                  {row.model}
                </span>
                <ModelField kind="sources" word={t("ui.ai.context_col_source")}>
                  <SourceChips sources={row.sources} engines={row.engines} />
                </ModelField>
                <ModelField kind="context" word={t("ui.ai.context_col_tokens")}>
                  {row.contextLength}
                </ModelField>
                <ModelUse counters={usageOf(row.model)} />
                <span className="ai_models_actions">
                  {row.isCloud && (
                    <button
                      type="button"
                      className="button button--ghost button--small ai_models_configure"
                      onClick={() => {
                        setConfiguring(row.model);
                      }}
                    >
                      {t("ui.ai.model_configure")}
                    </button>
                  )}
                  {detailsButton(row.model)}
                </span>
              </div>
            ))}
          </div>
        ))}

      {sorted.length > 0 && (
        <UsageTableFoot
          sortKeys={SORT_KEYS}
          sortKey={sortKey}
          onSort={(key) => {
            setSortKey(key);
            setPage(0);
          }}
          pageSizes={PAGE_SIZES}
          pageSize={pageSize}
          onPageSize={(size) => {
            setPageSize(size);
            setPage(0);
          }}
          page={currentPage}
          pageCount={pageCount}
          onPage={setPage}
        />
      )}

      {configured !== null && (
        <ModelDialog
          row={configured}
          onSaved={(saved) => {
            resource.setData(saved);
            setConfiguring(null);
          }}
          onCancel={() => {
            setConfiguring(null);
          }}
        />
      )}

      {(detailedCloud !== null || detailedEngine !== null) && (
        <ModelDetailsDialog
          cloud={detailedCloud}
          engine={detailedEngine}
          range={range}
          usage={usage}
          onClose={() => {
            setDetailing(null);
          }}
        />
      )}
    </section>
  );
}

interface ModelDialogProps {
  row: AiCloudModelView;
  /** The write landed, with the view it returned. */
  onSaved: (view: AiModelResponse) => void;
  onCancel: () => void;
}

/** A cloud name's dialog: its length and its price, each with the way back
 * to its default, written for that one name by Save. */
function ModelDialog({ row, onSaved, onCancel }: ModelDialogProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const lengthId = useId();
  const [text, setText] = useState<ModelText>(() => textOfRow(row));
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fallback = row.default_price;
  const length = parsedLength(text.length);
  const price = draftPrice(row, text);
  const isLengthValid = length !== null;
  const isPriceValid = price !== undefined;
  const isChanged = isLengthChanged(row, text) || isPriceChanged(row, text);
  const isDefaultLength =
    text.length.trim() === String(row.default_context_length);
  const isPriceDefault =
    fallback === null ||
    (text.input.trim() === String(fallback.input) &&
      text.output.trim() === String(fallback.output) &&
      text.currency === fallback.currency);

  const change = (next: Partial<ModelText>) => {
    setText((current) => ({ ...current, ...next }));
  };

  const handleSave = async () => {
    if (length === null || price === undefined) {
      return;
    }
    const update: AiModelUpdate = {};
    if (isLengthChanged(row, text)) {
      update.lengths = {
        [row.model]: length === row.default_context_length ? null : length,
      };
    }
    if (isPriceChanged(row, text)) {
      update.prices = {
        [row.model]:
          price === null || isDefaultPrice(row, price) ? null : price,
      };
    }
    setIsSaving(true);
    setError(null);
    try {
      onSaved(await apiPost<AiModelResponse>(MODEL_SET_PATH, update));
    } catch (cause: unknown) {
      setError(describeError(cause));
      setIsSaving(false);
    }
  };

  return (
    <DialogFrame
      title={titleText("ui.ai.model_configure_title", { model: row.model })}
      icon="settings"
      onClose={onCancel}
      isDirty={isChanged}
      foot={
        <>
          <button type="button" className="button" onClick={onCancel}>
            {t("ui.ai.cancel")}
          </button>
          <button
            type="button"
            className="button button--primary button--commit"
            disabled={!isChanged || !isLengthValid || !isPriceValid || isSaving}
            onClick={() => void handleSave()}
          >
            {isSaving ? <Spinner size={13} /> : <Icon name="check" size={14} />}
            {isSaving ? t("ui.ai.saving") : t("ui.ai.model_save")}
          </button>
        </>
      }
    >
      <div className="field">
        <label className="field_label" htmlFor={lengthId}>
          {t("ui.ai.model_context_length")}
        </label>
        <div className="ai_model_dialog_line">
          <input
            id={lengthId}
            className="input ai_model_dialog_length"
            inputMode="numeric"
            value={text.length}
            autoFocus
            onChange={(event) => {
              change({ length: event.target.value });
            }}
          />
          {!isDefaultLength && (
            <button
              type="button"
              className="button button--ghost button--small"
              onClick={() => {
                change({ length: String(row.default_context_length) });
              }}
            >
              {t("ui.ai.context_reset", {
                length: row.default_context_length,
              })}
            </button>
          )}
        </div>
        {!isLengthValid && (
          <span className="field_error">
            {t("code.context_length_invalid", {
              min: CONTEXT_LENGTH_MIN,
              max: CONTEXT_LENGTH_MAX,
            })}
          </span>
        )}
      </div>

      <div className="field">
        <div className="ai_model_dialog_prices">
          <label className="field">
            <span className="field_label">{t("ui.ai.price_input")}</span>
            <input
              className="input"
              inputMode="decimal"
              placeholder={t("ui.ai.no_price")}
              value={text.input}
              onChange={(event) => {
                change({ input: event.target.value });
              }}
            />
          </label>
          <label className="field">
            <span className="field_label">{t("ui.ai.price_output")}</span>
            <input
              className="input"
              inputMode="decimal"
              placeholder={t("ui.ai.no_price")}
              value={text.output}
              onChange={(event) => {
                change({ output: event.target.value });
              }}
            />
          </label>
          <Picker
            options={CURRENCY_OPTIONS.map((option) => ({
              id: option.id,
              name: t(option.labelKey),
            }))}
            value={text.currency}
            onChange={(id) => {
              change({ currency: id as AiPriceCurrency });
            }}
            label={t("ui.ai.price_currency")}
          />
        </div>
        <div className="ai_model_dialog_line ai_model_dialog_line--hint">
          <span className="field_hint">{t("ui.ai.price_unit")}</span>
          {!isPriceDefault && fallback !== null && (
            <button
              type="button"
              className="button button--ghost button--small"
              onClick={() => {
                change({
                  input: String(fallback.input),
                  output: String(fallback.output),
                  currency: fallback.currency,
                });
              }}
            >
              {t("ui.ai.price_reset", {
                price: `${formatPrice(fallback.currency, fallback.input)} / ${formatPrice(fallback.currency, fallback.output)}`,
              })}
            </button>
          )}
        </div>
        {!isPriceValid && (
          <span className="field_error">
            {t("code.price_invalid", { min: PRICE_MIN, max: PRICE_MAX })}
          </span>
        )}
      </div>

      {error !== null && (
        <div className="notice notice--error">
          <Icon name="alert" size={15} />
          <div className="notice_body">{error}</div>
        </div>
      )}
    </DialogFrame>
  );
}

interface ModelDetailsDialogProps {
  /** The cloud name shown, or null for an engine name. */
  cloud: AiCloudModelView | null;
  /** The engine name shown, or null for a cloud name. */
  engine: AiEngineModelView | null;
  range: AiUsageRange;
  /** The page's usage read of the range; null while it has none. */
  usage: AiUsageResponse | null;
  onClose: () => void;
}

/** A name's use over the range, in large type, then one box per source with
 * its use and its prices, or a machine's lengths. Edits nothing. */
function ModelDetailsDialog({
  cloud,
  engine,
  range,
  usage,
  onClose,
}: ModelDetailsDialogProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const model = cloud?.model ?? engine?.model ?? "";
  const sources = cloud?.sources ?? engine?.sources ?? [];
  const machines = engine?.machines ?? [];
  const row = usage?.models.find((entry) => entry.model === model);
  const upstreams = new Map(
    (row?.upstreams ?? []).map((entry) => [entry.upstream, entry]),
  );
  const price = cloud === null ? null : (cloud.price ?? cloud.default_price);

  return (
    <DialogFrame
      title={titleText("ui.ai.model_details_title", { model })}
      icon="dashboard"
      onClose={onClose}
      foot={
        <button type="button" className="button" onClick={onClose}>
          {t("ui.dialog.close")}
        </button>
      }
    >
      <span className="ai_model_details_range faint">
        {t(RANGE_WORD_KEYS[range])}
      </span>
      {usage === null ? (
        <div className="skeleton" style={{ height: 120 }} />
      ) : (
        <>
          <div className="ai_model_figures">
            <Figure
              label={t("ui.usage.header_requests")}
              value={formatCompact(row?.requests ?? 0)}
            />
            <Figure
              label={t("ui.usage.header_tokens")}
              value={formatCompact(row === undefined ? 0 : tokensOf(row))}
            />
            <Figure
              label={t("ui.usage.header_cost")}
              value={amountText(row === undefined ? {} : actualCostOf(row))}
            />
            <Figure
              label={t("ui.usage.header_equivalent_cost")}
              value={amountText(row === undefined ? {} : equivalentCostOf(row))}
            />
            {cloud !== null && (
              <Figure
                label={t("ui.ai.details_price")}
                value={priceText(price)}
                unit={price === null ? undefined : t("ui.ai.price_unit")}
              />
            )}
          </div>
          <div className="ai_model_boxes">
            {sources.map((source) => (
              <SourceBox
                key={`${source.origin}:${source.id}`}
                source={source}
                counters={upstreams.get(source.id)}
              />
            ))}
            {engine !== null &&
              machines.map((machine) => (
                <MachineBox
                  key={engineId(machine)}
                  machine={machine}
                  length={engine.context_length}
                  counters={upstreams.get(engineId(machine))}
                />
              ))}
          </div>
        </>
      )}
    </DialogFrame>
  );
}

interface FigureProps {
  label: string;
  value: string;
  unit?: string;
}

/** One figure in large type, its label above it. */
function Figure({ label, value, unit }: FigureProps) {
  return (
    <span className="ai_model_figure">
      <span className="ai_model_figure_label faint">{label}</span>
      <span className="ai_model_figure_value mono">{value}</span>
      {unit !== undefined && (
        <span className="ai_model_figure_unit faint">{unit}</span>
      )}
    </span>
  );
}

interface SourceBoxProps {
  source: AiModelSourceView;
  counters: AiUsageCounters | undefined;
}

/** An account's or a provider's box: its use of the name and its prices. */
function SourceBox({ source, counters }: SourceBoxProps) {
  return (
    <div className="ai_model_box">
      <div className="ai_model_box_head">
        <span className="ai_model_box_name">
          {sourceLabel(source)}
          {source.account_label !== "" && (
            <span
              className="ai_model_box_account faint"
              title={source.account_label}
            >
              {source.account_label}
            </span>
          )}
        </span>
        <span className="key_card_type">
          {source.origin === "account"
            ? t("ui.ai.source_account")
            : t("ui.ai.source_provider")}
        </span>
      </div>
      <BoxUsage counters={counters} />
      <dl className="ai_model_box_lines">
        <dt>{t("ui.ai.price_input")}</dt>
        <dd className="mono">
          {source.price === null
            ? t("ui.ai.no_price")
            : formatPrice(source.price.currency, source.price.input)}
        </dd>
        <dt>{t("ui.ai.price_output")}</dt>
        <dd className="mono">
          {source.price === null
            ? t("ui.ai.no_price")
            : formatPrice(source.price.currency, source.price.output)}
        </dd>
      </dl>
    </div>
  );
}

interface MachineBoxProps {
  machine: AiEngineModelMachineView;
  /** The name's length. */
  length: number;
  counters: AiUsageCounters | undefined;
}

/** A machine's box: its use of the name, its setting and the model's
 * trained length, the one that sets the name's length bright. */
function MachineBox({ machine, length, counters }: MachineBoxProps) {
  const valueClass = (value: number) =>
    `mono ${value === length ? "ai_model_box_in_force" : "faint"}`;
  return (
    <div className="ai_model_box">
      <div className="ai_model_box_head">
        <Link to={engineSettingsPath(machine)} className="ai_model_box_name">
          {machine.name}
        </Link>
        <span className="key_card_type">
          {moduleTitle(machine.module, machine.module)}
        </span>
      </div>
      <BoxUsage counters={counters} />
      <div className="ai_model_box_lengths">
        <span className={valueClass(machine.setting_context_length)}>
          {t("ui.ai.context_setting", {
            length: machine.setting_context_length,
          })}
        </span>
        {machine.trained_context_length > 0 && (
          <span className={valueClass(machine.trained_context_length)}>
            {t("ui.ai.context_trained", {
              length: machine.trained_context_length,
            })}
          </span>
        )}
      </div>
    </div>
  );
}

/** A box's requests, tokens, actual cost and equivalent cost, 0 and —
 * without use. */
function BoxUsage({ counters }: { counters: AiUsageCounters | undefined }) {
  return (
    <dl className="ai_model_box_lines">
      <dt>{t("ui.usage.header_requests")}</dt>
      <dd className="mono">{formatCompact(counters?.requests ?? 0)}</dd>
      <dt>{t("ui.usage.header_tokens")}</dt>
      <dd className="mono">
        {formatCompact(counters === undefined ? 0 : tokensOf(counters))}
      </dd>
      <dt>{t("ui.usage.header_cost")}</dt>
      <dd className="mono">
        {amountText(counters === undefined ? {} : actualCostOf(counters))}
      </dd>
      <dt>{t("ui.usage.header_equivalent_cost")}</dt>
      <dd className="mono">
        {amountText(counters === undefined ? {} : equivalentCostOf(counters))}
      </dd>
    </dl>
  );
}

interface ModelFieldProps {
  /** The field, the name of its place in the narrow card. */
  kind: string;
  /** Its column's head, shown over the value in the narrow card. */
  word: string;
  children: ReactNode;
}

/** One field of a row: its value, and its column's head over it in the
 * narrow card. */
function ModelField({ kind, word, children }: ModelFieldProps) {
  return (
    <span className={`ai_models_field ai_models_field--${kind}`}>
      <span className="ai_models_word">{word}</span>
      <span className="ai_models_field_value mono">{children}</span>
    </span>
  );
}

/** A row's requests, tokens, actual cost and equivalent cost over the
 * range; 0 and — without use. */
function ModelUse({ counters }: { counters: AiUsageCounters | undefined }) {
  const cost = (kind: AiCostKind) =>
    counters === undefined ? (
      <span className="faint">—</span>
    ) : (
      <AiUsageCost counters={counters} kind={kind} />
    );
  return (
    <span className="ai_models_use">
      <ModelField kind="requests" word={t("ui.usage.header_requests")}>
        {formatCompact(counters?.requests ?? 0)}
      </ModelField>
      <ModelField kind="tokens" word={t("ui.usage.header_tokens")}>
        {formatCompact(counters === undefined ? 0 : tokensOf(counters))}
      </ModelField>
      <ModelField kind="actual" word={t("ui.usage.header_cost")}>
        {cost("actual")}
      </ModelField>
      <ModelField kind="equivalent" word={t("ui.usage.header_equivalent_cost")}>
        {cost("equivalent")}
      </ModelField>
    </span>
  );
}

/** Amounts as the Activity tables' cells write them, `—` for none. */
function amountText(amounts: Record<string, number> | undefined): string {
  const text = formatAmounts(amounts);
  return text === "" ? "—" : text;
}

/** A price in force as its input and output joined by ` / `. */
function priceText(price: AiModelDefaultPrice | AiModelPrice | null): string {
  if (price === null) {
    return t("ui.ai.no_price");
  }
  return `${formatPrice(price.currency, price.input)} / ${formatPrice(price.currency, price.output)}`;
}

interface SourceChipsProps {
  sources: AiModelSourceView[];
  /** The engines that serve the name, whose chips come first. */
  engines?: string[];
}

/** One chip per engine and per source, the accounts and then the providers. */
function SourceChips({ sources, engines = [] }: SourceChipsProps) {
  return (
    <span className="ai_models_sources">
      {[...new Set(engines)].map((module) => (
        <span key={module} className="key_card_type">
          {moduleTitle(module, module)}
        </span>
      ))}
      {sources.map((source) => (
        <span key={`${source.origin}:${source.id}`} className="key_card_type">
          {sourceLabel(source)}
        </span>
      ))}
    </span>
  );
}
