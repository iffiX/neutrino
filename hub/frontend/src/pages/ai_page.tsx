import { useEffect, useState } from "react";

import { AiAccessPanel } from "../components/ai_access_panel";
import { AiJournalPanel } from "../components/ai_journal_panel";
import { AiModelsPanel } from "../components/ai_models_panel";
import { AiSourcesPanel } from "../components/ai_sources_panel";
import { AiTestPanel } from "../components/ai_test_panel";
import { AiUsageKeys } from "../components/ai_usage_keys";
import { AiUsageModels } from "../components/ai_usage_models";
import { AiUsageProviders } from "../components/ai_usage_providers";
import { ApplyBar } from "../components/apply_bar";
import { ErrorPanel } from "../components/error_panel";
import { Icon } from "../components/icon";
import { RangeSwitch } from "../components/range_switch";
import { StatusDot } from "../components/status_dot";
import { ToggleSwitch } from "../components/toggle_switch";
import { actualCostOf, equivalentCostOf, formatAmounts } from "../ai_usage";
import { apiPath, apiPost, describeCode, describeError } from "../api_client";
import { copyText } from "../copy_text";
import { formatCompact } from "../format_compact";
import { t, useLanguage } from "../i18n";
import { useApiResource } from "../use_api_resource";
import { HUB_EVENT_AI_USAGE, HUB_EVENT_CONFIG } from "../use_hub_events";
import type {
  AiUsageRange,
  AiUsageResponse,
  CliproxyApiStatusView,
} from "../api_types";

import "./ai_page.css";

/**
 * The AI gateway: one endpoint every machine's AI tools point at, forever.
 *
 * CLIProxyAPI does the actual serving; this page manages what the panel owns
 * around it — what the gateway is doing right now, the models it serves, the
 * accounts and providers it serves them from, the keys machines reach it with,
 * and the port it answers on. Each of those is its own panel, and the ones
 * that change something carry their own apply. The activity tables read the
 * same usage feed the dashboard summarises.
 */

const PORT_MIN = 1;
const PORT_MAX = 65535;
/** The one address the gateway listens on. */
const GATEWAY_HOST = "127.0.0.1";
const STATUS_PATH = "/hub/ai/gateway";
const USAGE_PATH = "/hub/ai/gateway/usage";
// What moves the gateway's own state and its numbers: the collector saying
// the counters or the served list changed, and any write to its settings.
const AI_INVALIDATE_ON = [
  { type: HUB_EVENT_AI_USAGE },
  { type: HUB_EVENT_CONFIG },
];

/** Which table of the usage area the chips are showing. */
type UsageView = "providers" | "keys" | "models";

/** The range the three tables read, the dashboard's chips. */
const RANGE_OPTIONS: { value: AiUsageRange; labelKey: string }[] = [
  { value: "day", labelKey: "ui.usage.range_day" },
  { value: "week", labelKey: "ui.usage.range_week" },
  { value: "month", labelKey: "ui.usage.range_month" },
  { value: "year", labelKey: "ui.usage.range_year" },
];
const RANGE_START: AiUsageRange = "month";

const COPIED_FLASH_MS = 1200;

interface ModelFamily {
  name: string;
  models: string[];
}

/** Group served names by their first dash-separated word, largest first. */
function toModelFamilies(models: string[]): ModelFamily[] {
  const byFamily = new Map<string, string[]>();
  for (const model of models) {
    const family = model.split("-")[0] ?? model;
    byFamily.set(family, [...(byFamily.get(family) ?? []), model]);
  }
  return [...byFamily.entries()]
    .map(([name, names]) => ({ name, models: [...names].sort() }))
    .sort((a, b) => b.models.length - a.models.length);
}

export function AiPage() {
  // Redrawn when the panel's language changes.
  useLanguage();
  const status = useApiResource<CliproxyApiStatusView>(STATUS_PATH, {
    invalidateOn: AI_INVALIDATE_ON,
  });
  const view = status.data;
  const [settingsError, setSettingsError] = useState<string | null>(null);
  const [settingsNotice, setSettingsNotice] = useState<string | null>(null);
  // The switches moved and not applied yet, by plugin key.
  const [pluginDraft, setPluginDraft] = useState<Record<string, boolean>>({});
  const [isBusy, setIsBusy] = useState(false);
  const [port, setPort] = useState<number | null>(null);
  const [isJournalOpen, setIsJournalOpen] = useState(false);
  const [isServingOpen, setIsServingOpen] = useState(false);
  const [copiedModel, setCopiedModel] = useState<string | null>(null);
  const [usageView, setUsageView] = useState<UsageView>("providers");
  const [range, setRange] = useState<AiUsageRange>(RANGE_START);
  const isInstalled = view !== null && view.is_installed;
  const usage = useApiResource<AiUsageResponse>(
    isInstalled ? apiPath(USAGE_PATH, { range }) : null,
    { invalidateOn: AI_INVALIDATE_ON },
  );
  const listenPort = view?.listen_port ?? null;

  // Seeded once: a refresh landing while somebody is typing a port must not
  // take the field back.
  useEffect(() => {
    setPort((current) => (current === null ? listenPort : current));
  }, [listenPort]);

  if (status.error !== null && view === null) {
    return (
      <div className="page">
        <h1>{t("ui.ai.title")}</h1>
        <ErrorPanel message={status.error} onRetry={status.reload} />
      </div>
    );
  }
  if (view === null) {
    return (
      <div className="page">
        <h1>{t("ui.ai.title")}</h1>
        <div className="skeleton" style={{ height: 240 }} />
      </div>
    );
  }
  if (!view.is_installed) {
    return (
      <div className="page">
        <h1>{t("ui.ai.title")}</h1>
        <div className="placeholder">
          <span>{t("ui.ai.not_installed")}</span>
          <span className="faint">{t("ui.ai.not_installed_hint")}</span>
        </div>
      </div>
    );
  }

  const endpoint = originWith(view.listen_port);
  const isPortDirty = port !== null && port !== view.listen_port;
  const isPortValid = port !== null && port >= PORT_MIN && port <= PORT_MAX;
  const plugins = (view.plugins ?? []).map((plugin) => ({
    ...plugin,
    is_enabled: pluginDraft[plugin.key] ?? plugin.is_enabled,
  }));
  const isPluginsDirty = (view.plugins ?? []).some(
    (plugin) =>
      (pluginDraft[plugin.key] ?? plugin.is_enabled) !== plugin.is_enabled,
  );
  // A plugin that turns off ends the answers it is sending.
  const isPluginTurnedOff = (view.plugins ?? []).some(
    (plugin) => plugin.is_enabled && pluginDraft[plugin.key] === false,
  );
  const isSettingsDirty = isPortDirty || isPluginsDirty;
  const hasToday =
    view.requests_today !== undefined || view.tokens_today !== undefined;
  const servedModels = view.served_models ?? [];
  const servedFamilies = toModelFamilies(servedModels);
  const today = { cost: view.cost_today, api_value: view.api_value_today };
  const costToday = formatAmounts(actualCostOf(today));
  const equivalentToday = formatAmounts(equivalentCostOf(today));

  const handleCopyModel = async (name: string) => {
    await copyText(name);
    setCopiedModel(name);
    window.setTimeout(() => {
      setCopiedModel((current) => (current === name ? null : current));
    }, COPIED_FLASH_MS);
  };

  const handleApplySettings = async () => {
    setIsBusy(true);
    setSettingsError(null);
    setSettingsNotice(null);
    try {
      status.setData(
        await apiPost<CliproxyApiStatusView>("/hub/ai/gateway/set", {
          listen_port: port,
          plugins: plugins.map(({ key, is_enabled }) => ({ key, is_enabled })),
        }),
      );
      setPluginDraft({});
      setSettingsNotice(t("ui.api.applied"));
    } catch (cause: unknown) {
      setSettingsError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  return (
    <div className="page ai_page">
      <header className="page_header">
        <div>
          <div className="page_title_row">
            <h1 className="page_title">{t("ui.ai.title")}</h1>
          </div>
        </div>
      </header>

      <section className="card">
        <div className="card_header">
          <div className="ai_activity_head">
            <div className="card_title">
              <h2>{t("ui.ai.activity")}</h2>
              <StatusDot
                tone={view.is_active ? "ok" : "error"}
                label={view.is_active ? t("state.running") : t("state.stopped")}
              />
              <StatusDot
                tone={view.is_reachable ? "ok" : "warn"}
                label={
                  view.is_reachable
                    ? t("state.answering")
                    : t("state.not_answering")
                }
              />
            </div>
            {servedFamilies.length > 0 ? (
              <div className="ai_serving field_hint ai_probe">
                <span>
                  {servedModels.length === 1
                    ? t("ui.ai.serving_count_one")
                    : t("ui.ai.serving_count", { count: servedModels.length })}
                </span>
                {servedFamilies.map((family) => (
                  <span key={family.name} className="badge">
                    {family.name}
                    <span className="ai_chip_count">
                      {family.models.length}
                    </span>
                  </span>
                ))}
                <button
                  type="button"
                  className="button button--ghost button--small"
                  onClick={() => {
                    setIsServingOpen((isOpen) => !isOpen);
                  }}
                >
                  <Icon
                    name={isServingOpen ? "chevron_down" : "chevron_right"}
                    size={13}
                  />
                </button>
              </div>
            ) : (
              <p className="field_hint ai_probe">
                {view.probe_code.length > 0
                  ? describeCode({
                      code: view.probe_code,
                      params: view.probe_params,
                    })
                  : t("ui.ai.waiting_probe")}
              </p>
            )}
          </div>
          <div className="ai_activity_actions">
            {hasToday && (
              <span className="ai_today">
                <span className="ai_today_item">
                  <span className="ai_today_value mono">
                    {formatCompact(view.requests_today ?? 0)}
                  </span>
                  <span className="ai_today_label">
                    {t("ui.ai.requests_today")}
                  </span>
                </span>
                <span className="ai_today_item">
                  <span className="ai_today_value mono">
                    {formatCompact(view.tokens_today ?? 0)}
                  </span>
                  <span className="ai_today_label">
                    {t("ui.ai.tokens_today")}
                  </span>
                </span>
                <span className="ai_today_item">
                  <span className="ai_today_value mono">
                    {costToday === "" ? "—" : costToday}
                  </span>
                  <span className="ai_today_label">
                    {t("ui.ai.cost_today")}
                  </span>
                </span>
                <span className="ai_today_item">
                  <span className="ai_today_value mono">
                    {equivalentToday === "" ? "—" : equivalentToday}
                  </span>
                  <span className="ai_today_label">
                    {t("ui.ai.equivalent_cost_today")}
                  </span>
                </span>
              </span>
            )}
            <button
              type="button"
              className="button button--ghost button--small"
              onClick={() => {
                setIsJournalOpen((isOpen) => !isOpen);
              }}
            >
              <Icon
                name={isJournalOpen ? "chevron_down" : "chevron_right"}
                size={13}
              />
              {t("ui.ai.journal")}
            </button>
          </div>
        </div>

        {isServingOpen && servedFamilies.length > 0 && (
          <div className="ai_serving_groups">
            {servedFamilies.map((family) => (
              <div key={family.name} className="ai_serving_group">
                <span className="ai_serving_family">{family.name}</span>
                <div className="ai_serving_pills">
                  {family.models.map((model) => (
                    <button
                      key={model}
                      type="button"
                      className="ai_model_pill mono"
                      title={t("ui.ai.copy_model")}
                      onClick={() => void handleCopyModel(model)}
                    >
                      {copiedModel === model ? t("ui.ai.copied") : model}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        <div className="ai_usage_switch">
          <div className="ai_service_chips">
            <button
              type="button"
              className={`ai_chip ${usageView === "providers" ? "ai_chip--on" : ""}`}
              onClick={() => {
                setUsageView("providers");
              }}
            >
              {t("ui.ai.view_providers")}
              {usage.data !== null && (
                <span className="ai_chip_count">
                  {usage.data.providers.length}
                </span>
              )}
            </button>
            <button
              type="button"
              className={`ai_chip ${usageView === "keys" ? "ai_chip--on" : ""}`}
              onClick={() => {
                setUsageView("keys");
              }}
            >
              {t("ui.ai.view_keys")}
              {usage.data !== null && (
                <span className="ai_chip_count">{usage.data.keys.length}</span>
              )}
            </button>
            <button
              type="button"
              className={`ai_chip ${usageView === "models" ? "ai_chip--on" : ""}`}
              onClick={() => {
                setUsageView("models");
              }}
            >
              {t("ui.ai.view_models")}
              {usage.data !== null && (
                <span className="ai_chip_count">
                  {usage.data.models.length}
                </span>
              )}
            </button>
          </div>
          <RangeSwitch
            options={RANGE_OPTIONS.map((option) => ({
              value: option.value,
              label: t(option.labelKey),
            }))}
            value={range}
            onChange={setRange}
          />
        </div>

        {usage.data !== null ? (
          usageView === "providers" ? (
            <AiUsageProviders
              providers={usage.data.providers}
              cnyPerUsd={usage.data.cny_per_usd}
            />
          ) : usageView === "keys" ? (
            <AiUsageKeys keys={usage.data.keys} />
          ) : (
            <AiUsageModels models={usage.data.models} />
          )
        ) : usage.isLoading ? (
          <div className="skeleton" style={{ height: 180 }} />
        ) : (
          <div className="placeholder">
            <span>{t("ui.ai.usage_unavailable")}</span>
          </div>
        )}

        <AiJournalPanel isOpen={isJournalOpen} />
      </section>

      <AiModelsPanel range={range} usage={usage.data} />

      <AiSourcesPanel
        isServingStale={view.is_serving_stale ?? false}
        onApplied={status.reload}
      />

      <AiAccessPanel
        endpoint={endpoint}
        keys={view.client_keys}
        usageKeys={usage.data?.keys ?? []}
        servedModels={servedModels}
        defaultModel={view.default_model ?? ""}
        hasAyakaleafOnDefault={view.has_ayakaleaf_on_default ?? false}
        onChanged={status.setData}
      />

      <AiTestPanel />

      <section
        className={`settings_group ${isSettingsDirty ? "settings_group--dirty" : ""}`}
      >
        <div className="settings_group_title">
          <h2>{t("ui.ai.gateway_settings")}</h2>
        </div>
        <div className="field_grid">
          <label className="field">
            <span className="field_label">{t("ui.ai.port")}</span>
            <input
              className="input"
              inputMode="numeric"
              value={port === null ? "" : String(port)}
              onChange={(event) => {
                setPort(Number(event.target.value) || 0);
              }}
            />
            <span className="field_hint">
              {isPortDirty
                ? t("ui.ai.port_moves_to", {
                    origin: originWith(port ?? 0),
                  })
                : t("ui.ai.port_reached_at", { origin: endpoint })}
            </span>
          </label>
        </div>
        {plugins.length > 0 && (
          <div className="field">
            <span className="field_label">{t("ui.ai.plugins")}</span>
            <div className="ai_plugins">
              {plugins.map((plugin) => (
                <div key={plugin.key} className="ai_plugin">
                  <ToggleSwitch
                    isOn={plugin.is_enabled}
                    label={t(`ui.ai.plugin_${plugin.key}`)}
                    description={t(`ui.ai.plugin_${plugin.key}_about`)}
                    isDisabled={isBusy}
                    onChange={(isOn) => {
                      setPluginDraft((draft) => ({
                        ...draft,
                        [plugin.key]: isOn,
                      }));
                      setSettingsNotice(null);
                    }}
                  />
                  {plugin.fault !== null && (
                    <span className="field_error" role="alert">
                      {describeCode(plugin.fault)}
                    </span>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
        <ApplyBar
          isDirty={isSettingsDirty}
          isApplyDisabled={!isPortValid}
          isBusy={isBusy}
          label={t("ui.ai.gateway_settings_apply")}
          hint={
            isPortValid
              ? isPortDirty
                ? t("ui.ai.port_apply_hint")
                : t("ui.ai.plugins_apply_hint")
              : t("ui.ai.port_range_hint", { low: PORT_MIN, high: PORT_MAX })
          }
          warning={
            isPortDirty
              ? t("ui.ai.port_apply_warning")
              : isPluginTurnedOff
                ? t("ui.ai.plugins_apply_warning")
                : undefined
          }
          error={settingsError}
          notice={settingsNotice}
          onReset={() => {
            setPort(view.listen_port);
            setPluginDraft({});
            setSettingsNotice(null);
          }}
          onApply={() => void handleApplySettings()}
        />
      </section>
    </div>
  );
}

// The gateway serves plain HTTP, whichever scheme the panel uses.
function originWith(port: number): string {
  return `http://${GATEWAY_HOST}:${port}`;
}
