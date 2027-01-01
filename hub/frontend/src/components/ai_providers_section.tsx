import { useState } from "react";
import { Link } from "react-router-dom";

import { ApplyBar } from "./apply_bar";
import { ErrorPanel } from "./error_panel";
import { Icon } from "./icon";
import { RowGrip } from "./row_grip";
import { ToggleSwitch } from "./toggle_switch";
import { Picker } from "./picker";
import { VaultPicker } from "./vault_picker";
import { apiPost, describeApplied, describeError } from "../api_client";
import { hasWord, t, useLanguage } from "../i18n";
import { moduleTitle } from "../module_title";
import { useApiResource } from "../use_api_resource";
import { useConfirm } from "../use_confirm";
import { useDraft } from "../use_draft";
import { HUB_EVENT_AI_USAGE } from "../use_hub_events";
import { movedRow, useRowDrag } from "../use_row_drag";
import type { RowGripHandlers } from "../use_row_drag";
import type {
  AiEngineProviderView,
  AiEngineProvidersResponse,
  AiProviderKind,
  AiProviderModel,
  AiProviderView,
  AiProvidersResponse,
  AiVendorEndpointView,
  AiVendorView,
  ApplyResult,
} from "../api_types";

import "./ai_providers_section.css";

/**
 * The AI providers panel: which endpoints the gateway forwards to, and in
 * which order it tries them.
 *
 * The order and the enabled flags are a draft this panel stages and its apply
 * bar commits, because a drag is a rearrangement of the whole list and
 * committing each step of it would restart the gateway. The records
 * themselves — adding, editing and deleting a provider — write where they are
 * entered, the way every other record list in the panel does. The providers
 * the hub generates from the machines' engines are rows of the same order,
 * with nothing to edit.
 */

const AI_PATH = "/hub/ai";
const AI_ENGINE_PATH = "/hub/ai/engine";
// What moves the engine rows: the hub saying the gateway's providers or its
// served list changed.
const ENGINE_INVALIDATE_ON = [{ type: HUB_EVENT_AI_USAGE }];
const AI_GATEWAY_APPLY_PATH = "/hub/ai/gateway/apply";

const PROVIDER_KINDS: AiProviderKind[] = [
  "anthropic",
  "openai",
  "gemini",
  "vertex",
  "xai",
  "meta",
  "custom",
];

// Placeholder per kind: the endpoint used when Base URL is left empty.
const PROVIDER_URL_PLACEHOLDERS: Record<AiProviderKind, string> = {
  anthropic: "https://api.anthropic.com",
  openai: "https://api.openai.com/v1",
  gemini: "https://generativelanguage.googleapis.com",
  vertex: "https://aiplatform.googleapis.com",
  xai: "https://api.x.ai/v1",
  meta: "https://api.meta.ai/v1",
  custom: "https://relay.example.com/v1",
};

/**
 * What the kind actually decides: which protocol the hub speaks to this
 * endpoint. It is not about who runs it — a relay reached over Anthropic's
 * protocol is "Anthropic", whoever serves the models behind it. Choosing by
 * vendor instead of by protocol is how an endpoint ends up being spoken to
 * in a language it does not answer.
 */
const PROVIDER_KIND_LABEL_KEYS: Record<AiProviderKind, string> = {
  anthropic: "ui.ai.kind_anthropic",
  openai: "ui.ai.kind_openai",
  gemini: "ui.ai.kind_gemini",
  vertex: "ui.ai.kind_vertex",
  xai: "ui.ai.kind_xai",
  meta: "ui.ai.kind_meta",
  custom: "ui.ai.kind_custom",
};

/** The **Custom** choice of the Vendor picker: the form with no preset. */
const VENDOR_CUSTOM = "custom";

/** A vendor and the endpoint of it a base URL names. */
interface VendorMatch {
  vendor: AiVendorView;
  endpoint: AiVendorEndpointView;
}

/** What the list starts from: the providers as stored. */
function providersOf(response: AiProvidersResponse): AiProviderView[] {
  return response.providers;
}

/** The order the gateway tries the providers in, as stored. */
function orderOf(response: AiProvidersResponse): string[] {
  return response.order;
}

/** The id of a machine's engine in the order. */
function engineId(provider: AiEngineProviderView): string {
  return `${provider.module}:${provider.device_id}`;
}

/**
 * The rows' ids in the order they are drawn: an engine the order
 * lacks at the top, and a stored one it lacks at the end.
 */
function rowIds(
  order: string[],
  providers: AiProviderView[],
  engineProviders: AiEngineProviderView[],
): string[] {
  const stored = providers.map((provider) => provider.id);
  const generated = engineProviders.map(engineId);
  return [
    ...generated.filter((id) => !order.includes(id)),
    ...order.filter((id) => stored.includes(id) || generated.includes(id)),
    ...stored.filter((id) => !order.includes(id)),
  ];
}

/** The order after a drop: the drawn rows as moved, and each id with no row
 * now at the place it held. */
function orderAfter(order: string[], moved: string[]): string[] {
  const rows = [...moved];
  const kept = order.map((id) => (moved.includes(id) ? rows.shift() : id));
  return [...kept, ...rows].filter((id) => id !== undefined);
}

interface AiProvidersSectionProps {
  /** The gateway is running an older set of providers than the stored ones. */
  isServingStale: boolean;
  /** Called once the gateway has been reloaded from the stored providers. */
  onApplied: () => void;
}

export function AiProvidersSection({
  isServingStale,
  onApplied,
}: AiProvidersSectionProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const resource = useApiResource<AiProvidersResponse>(AI_PATH);
  const engines = useApiResource<AiEngineProvidersResponse>(AI_ENGINE_PATH, {
    invalidateOn: ENGINE_INVALIDATE_ON,
  });
  const engineProviders = engines.data?.providers ?? [];
  const vendors = resource.data?.vendors ?? [];
  const providersDraft = useDraft(resource.data, providersOf);
  const saved = resource.data?.providers ?? [];
  const draft = providersDraft.draft ?? [];
  const setDraft = providersDraft.setDraft;
  const orderDraft = useDraft(resource.data, orderOf);
  const order = orderDraft.draft ?? [];
  const rows = rowIds(order, draft, engineProviders);
  const [isAdding, setIsAdding] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [isBusy, setIsBusy] = useState(false);
  const [applyError, setApplyError] = useState<string | null>(null);
  const [applyNotice, setApplyNotice] = useState<string | null>(null);
  const drag = useRowDrag(rows, (fromIndex, toIndex) => {
    orderDraft.setDraft(orderAfter(order, movedRow(rows, fromIndex, toIndex)));
  });

  const changedProviders = draft.filter(
    (provider) =>
      saved.find((stored) => stored.id === provider.id)?.is_enabled !==
      provider.is_enabled,
  );
  const isOrderDirty =
    rows.join("\n") !==
    rowIds(resource.data?.order ?? [], draft, engineProviders).join("\n");
  const hasDrafts = isOrderDirty || changedProviders.length > 0;

  // A row under the edit form is not a row to drag, and one provider has
  // nowhere to go.
  const isReorderable = rows.length > 1 && editingId === null;

  const foldSaved = (change: (list: AiProviderView[]) => AiProviderView[]) => {
    if (resource.data !== null) {
      resource.setData({
        ...resource.data,
        providers: change(resource.data.providers),
      });
    }
  };

  const handleSaved = (savedProvider: AiProviderView) => {
    const fold = (list: AiProviderView[]) =>
      list.some((provider) => provider.id === savedProvider.id)
        ? list.map((provider) =>
            provider.id === savedProvider.id ? savedProvider : provider,
          )
        : [...list, savedProvider];
    foldSaved(fold);
    setDraft(fold);
    setIsAdding(false);
    setEditingId(null);
  };

  const handleDeleted = (providerId: string) => {
    const drop = (list: AiProviderView[]) =>
      list.filter((provider) => provider.id !== providerId);
    foldSaved(drop);
    setDraft(drop);
    drag.cancel();
  };

  const handleToggle = (providerId: string, isEnabled: boolean) => {
    setDraft((current) =>
      current.map((provider) =>
        provider.id === providerId
          ? { ...provider, is_enabled: isEnabled }
          : provider,
      ),
    );
  };

  const handleApply = async () => {
    setIsBusy(true);
    setApplyError(null);
    setApplyNotice(null);
    try {
      for (const provider of changedProviders) {
        await apiPost<AiProviderView>("/hub/ai/provider/set", {
          provider_id: provider.id,
          is_enabled: provider.is_enabled,
        });
      }
      if (isOrderDirty) {
        await apiPost("/hub/ai/provider/order/set", {
          provider_ids: orderAfter(order, rows),
        });
      }
      const result = await apiPost<ApplyResult>(AI_GATEWAY_APPLY_PATH);
      setApplyNotice(describeApplied(result));
      resource.reload();
      onApplied();
    } catch (cause: unknown) {
      setApplyError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  const handleReset = () => {
    providersDraft.reset();
    orderDraft.reset();
    drag.cancel();
    setApplyError(null);
    setApplyNotice(null);
  };

  return (
    <section
      className={`settings_group ${hasDrafts ? "settings_group--dirty" : ""}`}
    >
      <div className="settings_group_title">
        <h2>{t("ui.ai.providers_title")}</h2>
        {!isAdding && (
          <button
            type="button"
            className="button credentials_section_action"
            onClick={() => {
              setIsAdding(true);
            }}
          >
            <Icon name="plus" size={14} />
            {t("ui.ai.add_provider")}
          </button>
        )}
      </div>
      <p className="field_hint">{t("ui.ai.providers_hint")}</p>

      {resource.error !== null && (
        <ErrorPanel message={resource.error} onRetry={resource.reload} />
      )}

      {isAdding && (
        <ProviderForm
          vendors={vendors}
          onSaved={handleSaved}
          onCancel={() => {
            setIsAdding(false);
          }}
        />
      )}

      {draft.length === 0 && engineProviders.length === 0 && !isAdding ? (
        <div className="keys_empty">
          <Icon name="nodes" size={22} />
          <span className="keys_empty_title">{t("ui.ai.providers_empty")}</span>
          <span className="keys_empty_hint">
            {t("ui.ai.providers_empty_hint")}
          </span>
        </div>
      ) : (
        <div className="ai_providers_list">
          {rows.map((rowId, index) => {
            const dragged = {
              rowRef: (node: HTMLDivElement | null) => {
                drag.register(rowId, node);
              },
              isReorderable,
              isDragging: drag.isDragging(rowId),
              shiftY: drag.shiftOf(index),
              grip: drag.gripOf(rowId),
            };
            const generated = engineProviders.find(
              (item) => engineId(item) === rowId,
            );
            if (generated !== undefined) {
              return (
                <EngineProviderRow key={rowId} value={generated} {...dragged} />
              );
            }
            const provider = draft.find((item) => item.id === rowId);
            if (provider === undefined) {
              return null;
            }
            return editingId === provider.id ? (
              <ProviderForm
                key={provider.id}
                vendors={vendors}
                initial={provider}
                onSaved={handleSaved}
                onCancel={() => {
                  setEditingId(null);
                }}
              />
            ) : (
              <ProviderRow
                key={provider.id}
                value={provider}
                {...dragged}
                onToggle={(isEnabled) => {
                  handleToggle(provider.id, isEnabled);
                }}
                onEdit={() => {
                  setEditingId(provider.id);
                }}
                onDeleted={handleDeleted}
              />
            );
          })}
        </div>
      )}

      <ApplyBar
        isDirty={hasDrafts || isServingStale}
        hasChanges={hasDrafts}
        isBusy={isBusy}
        label={t("ui.ai.providers_apply")}
        hint={
          hasDrafts
            ? t("ui.ai.providers_apply_hint")
            : t("ui.ai.providers_apply_stale_hint")
        }
        warning={t("ui.ai.providers_apply_warning")}
        error={applyError}
        notice={applyNotice}
        onReset={handleReset}
        onApply={() => void handleApply()}
      />
    </section>
  );
}

interface ProviderFormProps {
  /** The vendor presets, in the table's order. */
  vendors: AiVendorView[];
  initial?: AiProviderView;
  onSaved: (provider: AiProviderView) => void;
  onCancel: () => void;
}

/**
 * A provider's form: **Vendor** first, whose preset fills the kind, the base
 * URL and the model names, and **Custom**, the form with no preset. The
 * pickers show the vendor and the endpoint the base URL names.
 */
function ProviderForm({
  vendors,
  initial,
  onSaved,
  onCancel,
}: ProviderFormProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const [name, setName] = useState(initial?.name ?? "");
  const [kind, setKind] = useState<AiProviderKind>(
    initial?.kind ?? "anthropic",
  );
  const [baseUrl, setBaseUrl] = useState(initial?.base_url ?? "");
  const [modelsText, setModelsText] = useState(
    serializeModels(initial?.models ?? []),
  );
  const [secretId, setSecretId] = useState<string | null>(
    initial?.secret_id ?? null,
  );
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isEditing = initial !== undefined;
  const isReady = name.trim().length > 0 && (isEditing || secretId !== null);
  const match = matchEndpoint(vendors, baseUrl);
  const isCustom = match === null;

  // Writes a vendor's name into the Name field while the field is empty or
  // holds the name of the vendor shown before the pick.
  const fillName = (vendor: AiVendorView | null) => {
    const shownName = match === null ? null : vendorName(match.vendor.id);
    if (name.trim().length === 0 || name === shownName) {
      setName(vendor === null ? "" : vendorName(vendor.id));
    }
  };

  const fillEndpoint = (endpoint: AiVendorEndpointView) => {
    setKind(endpoint.kind);
    setBaseUrl(endpoint.base_url);
    setModelsText(endpoint.models.join("\n"));
  };

  const handlePickVendor = (id: string) => {
    const vendor = vendors.find((entry) => entry.id === id) ?? null;
    const endpoint = vendor?.endpoints[0];
    fillName(vendor);
    if (vendor === null || endpoint === undefined) {
      setBaseUrl("");
      setModelsText("");
      return;
    }
    fillEndpoint(endpoint);
  };

  const handlePickEndpoint = (id: string) => {
    const endpoint = match?.vendor.endpoints.find((entry) => entry.id === id);
    if (match === null || endpoint === undefined) {
      return;
    }
    fillName(match.vendor);
    fillEndpoint(endpoint);
  };

  const handleSubmit = async () => {
    setIsSaving(true);
    setError(null);
    try {
      const payload = {
        name: name.trim(),
        kind,
        base_url: baseUrl.trim(),
        secret_id: secretId,
        models: parseModels(modelsText),
      };
      const saved = isEditing
        ? await apiPost<AiProviderView>("/hub/ai/provider/set", {
            provider_id: initial.id,
            ...payload,
          })
        : await apiPost<AiProviderView>("/hub/ai/provider/add", payload);
      onSaved(saved);
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="inline_form">
      <div className="section_label">
        {isEditing
          ? t("ui.ai.edit_provider", { name: initial.name })
          : t("ui.ai.new_provider")}
      </div>
      <div className="credentials_form_row ai_provider_vendor_row">
        <Picker
          options={[
            ...vendors.map((vendor) => ({
              id: vendor.id,
              name: vendorName(vendor.id),
            })),
            { id: VENDOR_CUSTOM, name: t("ui.ai.vendor_custom") },
          ]}
          value={match === null ? VENDOR_CUSTOM : match.vendor.id}
          onChange={handlePickVendor}
          label={t("ui.ai.field_vendor")}
        />
        {match !== null && match.vendor.endpoints.length > 1 && (
          <Picker
            options={match.vendor.endpoints.map((endpoint) => ({
              id: endpoint.id,
              name: endpointName(endpoint.id),
            }))}
            value={match.endpoint.id}
            onChange={handlePickEndpoint}
            label={t("ui.ai.field_endpoint")}
          />
        )}
      </div>
      <div className="credentials_form_row">
        <label className="field">
          <span className="field_label">{t("ui.ai.field_name")}</span>
          <input
            className="input"
            value={name}
            placeholder={t("ui.ai.name_placeholder")}
            autoFocus
            onChange={(event) => {
              setName(event.target.value);
            }}
          />
        </label>
        {isCustom && (
          <Picker
            options={PROVIDER_KINDS.map((option) => ({
              id: option,
              name: t(PROVIDER_KIND_LABEL_KEYS[option]),
            }))}
            value={kind}
            onChange={(id) => {
              setKind(id as AiProviderKind);
            }}
            label={t("ui.ai.field_kind")}
          />
        )}
      </div>
      <label className="field">
        <span className="field_label">{t("ui.ai.field_base_url")}</span>
        <input
          className="input"
          value={baseUrl}
          placeholder={PROVIDER_URL_PLACEHOLDERS[kind]}
          spellCheck={false}
          onChange={(event) => {
            setBaseUrl(event.target.value);
          }}
        />
        <span className="field_hint">{t("ui.ai.base_url_hint")}</span>
      </label>
      <label className="field">
        <span className="field_label">{t("ui.ai.field_models")}</span>
        <textarea
          className="input"
          rows={3}
          spellCheck={false}
          placeholder={"claude-fable-5\nrelay-model-name = claude-opus-5"}
          value={modelsText}
          onChange={(event) => {
            setModelsText(event.target.value);
          }}
        />
        <span className="field_hint">{t("ui.ai.models_hint")}</span>
      </label>
      <VaultPicker
        kind="token"
        value={secretId}
        onChange={setSecretId}
        label={t("ui.ai.field_token")}
        hint={t("ui.ai.token_hint")}
      />
      {error !== null && <span className="field_error">{error}</span>}
      <div className="inline_form_actions">
        <button
          type="button"
          className="button button--ghost"
          onClick={onCancel}
        >
          {t("ui.ai.cancel")}
        </button>
        <button
          type="button"
          className="button button--primary"
          disabled={!isReady || isSaving}
          onClick={() => void handleSubmit()}
        >
          <Icon name="check" size={14} />
          {isSaving ? t("ui.ai.saving") : t("ui.ai.save_provider")}
        </button>
      </div>
    </div>
  );
}

/** What the drag hands each row of the list. */
interface DraggedRowProps {
  rowRef: (node: HTMLDivElement | null) => void;
  isReorderable: boolean;
  isDragging: boolean;
  shiftY: number;
  grip: RowGripHandlers;
}

interface ProviderRowProps extends DraggedRowProps {
  value: AiProviderView;
  onToggle: (isEnabled: boolean) => void;
  onEdit: () => void;
  onDeleted: (providerId: string) => void;
}

function ProviderRow({
  value,
  rowRef,
  isReorderable,
  isDragging,
  shiftY,
  grip,
  onToggle,
  onEdit,
  onDeleted,
}: ProviderRowProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const [error, setError] = useState<string | null>(null);
  const [isBusy, setIsBusy] = useState(false);
  const confirm = useConfirm();

  const hasToken = value.secret_id !== null;
  const endpoint =
    value.base_url.length > 0 ? value.base_url : t("ui.ai.default_endpoint");
  const servingLabel = value.is_enabled
    ? t("ui.ai.serving_label")
    : t("ui.ai.not_serving_label");

  const handleDelete = () => {
    confirm.ask({
      title: t("ui.ai.provider_delete_title", { name: value.name }),
      body: t("ui.ai.provider_delete_body"),
      confirmLabel: t("ui.ai.delete"),
      onConfirm: () => void deleteProvider(),
    });
  };

  const deleteProvider = async () => {
    setIsBusy(true);
    setError(null);
    try {
      await apiPost("/hub/ai/provider/remove", { provider_id: value.id });
      onDeleted(value.id);
    } catch (cause: unknown) {
      setError(describeError(cause));
      setIsBusy(false);
    }
  };

  return (
    <div
      ref={rowRef}
      className={`ai_provider_row ${isDragging ? "ai_provider_row--dragging" : ""}`}
      style={
        shiftY === 0 ? undefined : { transform: `translateY(${shiftY}px)` }
      }
    >
      <div className="ai_provider_line">
        <RowGrip isReorderable={isReorderable} handlers={grip} />

        <span className="ai_provider_name">{value.name}</span>
        <span className="key_card_type">{value.kind}</span>
        <span
          className={`key_card_tag ${hasToken ? "key_card_tag--used" : ""}`}
        >
          <Icon name="lock" size={11} />
          {hasToken ? t("state.keyed") : t("state.no_key")}
        </span>
        <span className="ai_provider_url mono" title={endpoint}>
          {endpoint}
        </span>

        <div className="ai_provider_actions">
          <span
            className="ai_provider_toggle"
            title={hasToken ? servingLabel : t("ui.ai.needs_token")}
          >
            <ToggleSwitch
              isOn={value.is_enabled}
              isDisabled={!hasToken}
              label={servingLabel}
              onChange={onToggle}
            />
          </span>
          <button
            type="button"
            className="button button--ghost button--small"
            disabled={isBusy}
            onClick={onEdit}
          >
            <Icon name="edit" size={13} />
            {t("ui.ai.edit")}
          </button>
          <button
            type="button"
            className="button button--ghost button--small button--danger"
            disabled={isBusy}
            onClick={handleDelete}
          >
            <Icon name="trash" size={13} />
            {t("ui.ai.delete")}
          </button>
        </div>
      </div>

      {error !== null && <span className="field_error">{error}</span>}
      {confirm.modal}
    </div>
  );
}

/** The machine page on the engine's tab, with its Models panel open. */
function engineModelsPath(provider: AiEngineProviderView): string {
  return `/agents/${encodeURIComponent(provider.device_id)}?module=${provider.module}&configure=1`;
}

interface EngineProviderRowProps extends DraggedRowProps {
  value: AiEngineProviderView;
}

/** A provider the hub generates from one machine's engine: its machine, its
 * models, and a link to the machine's Models panel. */
function EngineProviderRow({
  value,
  rowRef,
  isReorderable,
  isDragging,
  shiftY,
  grip,
}: EngineProviderRowProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const models = value.models.join(", ");
  return (
    <div
      ref={rowRef}
      className={`ai_provider_row ${isDragging ? "ai_provider_row--dragging" : ""}`}
      style={
        shiftY === 0 ? undefined : { transform: `translateY(${shiftY}px)` }
      }
    >
      <div className="ai_provider_line">
        <RowGrip isReorderable={isReorderable} handlers={grip} />
        <span className="ai_provider_name">
          {t("ui.ai.engine_provider", {
            machine: value.name,
            engine: moduleTitle(value.module, value.module),
          })}
        </span>
        <span className="ai_provider_models mono" title={models}>
          {models}
        </span>
        <div className="ai_provider_actions">
          <Link
            to={engineModelsPath(value)}
            className="button button--ghost button--small"
          >
            {t("ui.ai.engine_models")}
          </Link>
        </div>
      </div>
    </div>
  );
}

/** A base URL compared without a trailing slash and with its host in any
 * case. */
function normalizedUrl(url: string): string {
  const trimmed = url.trim();
  try {
    const parsed = new URL(trimmed);
    const path = parsed.pathname.replace(/\/+$/, "");
    return `${parsed.protocol}//${parsed.host}${path}${parsed.search}`;
  } catch {
    return trimmed.replace(/\/+$/, "");
  }
}

/** The vendor and endpoint whose base URL equals the field's, else null. */
function matchEndpoint(
  vendors: AiVendorView[],
  baseUrl: string,
): VendorMatch | null {
  if (baseUrl.trim().length === 0) {
    return null;
  }
  const wanted = normalizedUrl(baseUrl);
  for (const vendor of vendors) {
    for (const endpoint of vendor.endpoints) {
      if (normalizedUrl(endpoint.base_url) === wanted) {
        return { vendor, endpoint };
      }
    }
  }
  return null;
}

function vendorName(id: string): string {
  const key = `ui.ai.vendor_${id}`;
  return hasWord(key) ? t(key) : id;
}

function endpointName(id: string): string {
  const key = `ui.ai.endpoint_${id}`;
  return hasWord(key) ? t(key) : id;
}

function serializeModels(models: AiProviderModel[]): string {
  return models
    .map((model) =>
      model.alias.length > 0 && model.alias !== model.name
        ? `${model.name} = ${model.alias}`
        : model.name,
    )
    .join("\n");
}

function parseModels(text: string): AiProviderModel[] {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line.length > 0)
    .map((line) => {
      const [name = "", alias = ""] = line
        .split("=")
        .map((part) => part.trim());
      return { name, alias };
    })
    .filter((model) => model.name.length > 0);
}
