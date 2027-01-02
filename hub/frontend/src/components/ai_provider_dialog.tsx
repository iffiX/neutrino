import { useState } from "react";

import { DialogFrame } from "./dialog_frame";
import { Icon } from "./icon";
import { Picker } from "./picker";
import { VaultPicker } from "./vault_picker";
import { endpointName, vendorName } from "../ai_provider_labels";
import { apiPost, describeError } from "../api_client";
import { t, useLanguage } from "../i18n";
import type {
  AiProviderKind,
  AiProviderModel,
  AiProviderView,
  AiVendorEndpointView,
  AiVendorView,
} from "../api_types";

import "./ai_provider_dialog.css";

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

interface AiProviderDialogProps {
  /** The vendor presets, in the table's order. */
  vendors: AiVendorView[];
  /** The provider to edit; a new one without it. */
  initial?: AiProviderView;
  onSaved: (provider: AiProviderView) => void;
  onCancel: () => void;
}

/**
 * The dialog that adds a provider or edits one: **Vendor** first, whose preset
 * fills the kind, the base URL and the model names, and **Custom**, the form
 * with no preset. The pickers show the vendor and the endpoint the base URL
 * names.
 */
export function AiProviderDialog({
  vendors,
  initial,
  onSaved,
  onCancel,
}: AiProviderDialogProps) {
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
  const isChanged =
    name !== (initial?.name ?? "") ||
    kind !== (initial?.kind ?? "anthropic") ||
    baseUrl !== (initial?.base_url ?? "") ||
    modelsText !== serializeModels(initial?.models ?? []) ||
    secretId !== (initial?.secret_id ?? null);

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
    <DialogFrame
      title={
        isEditing
          ? t("ui.ai.edit_provider", { name: initial.name })
          : t("ui.ai.add_provider")
      }
      icon={isEditing ? "edit" : "plus"}
      hasHeadClose={false}
      isDirty={isChanged}
      onClose={onCancel}
      foot={
        <>
          <button type="button" className="button" onClick={onCancel}>
            {t("ui.ai.cancel")}
          </button>
          <button
            type="button"
            className="button button--primary button--commit"
            disabled={!isReady || !isChanged || isSaving}
            onClick={() => void handleSubmit()}
          >
            <Icon name="check" size={14} />
            {isSaving ? t("ui.ai.saving") : t("ui.ai.save_provider")}
          </button>
        </>
      }
    >
      <div className="ai_provider_fields">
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
          isFocused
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
      <div className="ai_provider_fields">
        <label className="field">
          <span className="field_label">{t("ui.ai.field_name")}</span>
          <input
            className="input"
            value={name}
            placeholder={t("ui.ai.name_placeholder")}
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
    </DialogFrame>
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
