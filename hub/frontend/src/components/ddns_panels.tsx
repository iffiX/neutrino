import { useEffect, useRef, useState } from "react";

import { ApplyBar } from "./apply_bar";
import { ErrorPanel } from "./error_panel";
import { HostnameFields } from "./hostname_fields";
import { KeptSecretRow } from "./kept_secret_row";
import { Picker } from "./picker";
import { StatusDot } from "./status_dot";
import type { StatusTone } from "./status_dot";
import { ToggleSwitch } from "./toggle_switch";
import { apiPost, describeError } from "../api_client";
import { formatTimeAgo } from "../format_duration";
import { t, useLanguage } from "../i18n";
import { useApiResource } from "../use_api_resource";
import { useConfirm } from "../use_confirm";
import { useDraft } from "../use_draft";
import { HUB_EVENT_CONFIG } from "../use_hub_events";
import type {
  DdnsProvider,
  DdnsSecretSetRequest,
  DdnsSetRequest,
  DdnsState,
  DdnsView,
} from "../api_types";

import "./relay_panels.css";

/**
 * DDNS: the hub writes its public addresses into a domain's A and AAAA
 * records at the person's DNS host, and gives clients the domain with the
 * public port. A status panel reads the records as last written, and a
 * settings panel with its own apply bar stores the provider, its
 * credentials, the domain and the port.
 */

const DDNS_PATH = "/hub/overlay/ddns";

// The card's switch and the section's own writes move its file.
const DDNS_INVALIDATE_ON = [
  { type: HUB_EVENT_CONFIG, key: "overlay/ddns.json" },
];

/** How often the status is read; the updates run on the hub's own clock. */
const DDNS_RELOAD_MS = 10000;

const PROVIDERS: DdnsProvider[] = ["cloudflare", "aliyun", "dnspod", "he"];

/** The providers given the full hostname, which list no domains. */
const HOSTNAME_PROVIDERS: DdnsProvider[] = ["he"];

const HOSTNAME_PLACEHOLDER = "home.example.com";

const PROVIDER_KEYS: Record<DdnsProvider, string> = {
  cloudflare: "ui.overlay.ddns_provider_cloudflare",
  aliyun: "ui.overlay.ddns_provider_aliyun",
  dnspod: "ui.overlay.ddns_provider_dnspod",
  he: "ui.overlay.ddns_provider_he",
};

/** The label of each provider's key ID; null where it has none. */
const PROVIDER_KEY_ID_KEYS: Record<DdnsProvider, string | null> = {
  cloudflare: null,
  aliyun: "ui.overlay.ddns_access_key_id",
  dnspod: "ui.overlay.ddns_secret_id",
  he: null,
};

/** The label of each provider's secret. */
const PROVIDER_SECRET_KEYS: Record<DdnsProvider, string> = {
  cloudflare: "ui.overlay.ddns_api_token",
  aliyun: "ui.overlay.ddns_access_key_secret",
  dnspod: "ui.overlay.ddns_secret_key",
  he: "ui.overlay.ddns_he_key",
};

const STATE_TONES: Record<DdnsState, StatusTone> = {
  disabled: "idle",
  not_configured: "idle",
  vault_locked: "error",
  updating: "warn",
  updated: "ok",
  update_failed: "error",
};

interface DdnsSectionProps {
  /** Called when the state moves, so the page's card, whose "active" is the
   * state `updated`, is read again at the same moment. */
  onStateChange?: (state: DdnsState) => void;
}

export function DdnsSection({ onStateChange }: DdnsSectionProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const resource = useApiResource<DdnsView>(DDNS_PATH, {
    invalidateOn: DDNS_INVALIDATE_ON,
  });
  const view = resource.data;
  const state = view?.state ?? null;
  const onStateChangeRef = useRef(onStateChange);
  onStateChangeRef.current = onStateChange;
  const seenStateRef = useRef<DdnsState | null>(null);
  useEffect(() => {
    if (state === null) {
      return;
    }
    if (seenStateRef.current !== null && seenStateRef.current !== state) {
      onStateChangeRef.current?.(state);
    }
    seenStateRef.current = state;
  }, [state]);

  const reload = resource.reload;
  useEffect(() => {
    const timer = window.setInterval(() => {
      if (!document.hidden) {
        reload();
      }
    }, DDNS_RELOAD_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [reload]);

  if (resource.error !== null && view === null) {
    return <ErrorPanel message={resource.error} onRetry={resource.reload} />;
  }

  if (view === null) {
    return <div className="skeleton" style={{ height: 320 }} />;
  }

  return (
    <>
      <div className="overlay_product_header">
        <div className="page_title_row">
          <h2>{t("ui.overlay.ddns_title")}</h2>
        </div>
      </div>
      <DdnsStatusPanel view={view} />
      <DdnsSettingsPanel view={view} onChanged={resource.setData} />
    </>
  );
}

interface DdnsStatusPanelProps {
  view: DdnsView;
}

/** Where the records stand: the addresses last written and when. */
function DdnsStatusPanel({ view }: DdnsStatusPanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  return (
    <section className="settings_group">
      <div className="settings_group_title">
        <h2>{t("ui.overlay.ddns_status_title")}</h2>
        <span className="badge">
          <StatusDot tone={STATE_TONES[view.state]} />
          {t(`state.ddns_${view.state}`)}
        </span>
      </div>
      {view.last_error !== "" && (
        <p className="relay_error">{view.last_error}</p>
      )}
      <div className="relay_facts">
        <div className="relay_fact">
          <span className="field_label">
            {t("ui.overlay.ddns_current_ipv4")}
          </span>
          <span className="relay_fact_value">{view.ipv4 || "—"}</span>
        </div>
        <div className="relay_fact">
          <span className="field_label">
            {t("ui.overlay.ddns_current_ipv6")}
          </span>
          <span className="relay_fact_value">{view.ipv6 || "—"}</span>
        </div>
        <div className="relay_fact">
          <span className="field_label">{t("ui.overlay.ddns_updated_at")}</span>
          <span className="relay_fact_value">
            {formatTimeAgo(view.updated_at === "" ? null : view.updated_at)}
          </span>
        </div>
        <div className="relay_fact">
          <span className="field_label">{t("ui.overlay.ddns_address")}</span>
          <span className="relay_fact_value">{view.url || "—"}</span>
        </div>
      </div>
    </section>
  );
}

/** The settings as the form edits them; the port stays text until applied,
 * and the secret stays empty until a new one is typed. */
interface DdnsDraft {
  provider: DdnsProvider;
  zone: string;
  subdomain: string;
  hostname: string;
  publicPort: string;
  isIpv4Enabled: boolean;
  isIpv6Enabled: boolean;
  keyId: string;
  secret: string;
}

function draftOf(view: DdnsView): DdnsDraft {
  return {
    provider: view.provider,
    zone: view.zone,
    subdomain: view.subdomain,
    hostname: view.hostname,
    publicPort: String(view.public_port),
    isIpv4Enabled: view.is_ipv4_enabled,
    isIpv6Enabled: view.is_ipv6_enabled,
    keyId: view.key_id,
    secret: "",
  };
}

interface DdnsSettingsPanelProps {
  view: DdnsView;
  onChanged: (view: DdnsView) => void;
}

/** Where the records go: the provider and its credentials, the domain, the
 * port, and which records are written. */
function DdnsSettingsPanel({ view, onChanged }: DdnsSettingsPanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const confirm = useConfirm();
  const { draft, setDraft, isDirty, reset } = useDraft(view, draftOf);
  const [revision, setRevision] = useState(0);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (draft === null) {
    return null;
  }

  const forget = async () => {
    setIsBusy(true);
    setError(null);
    const request: DdnsSecretSetRequest = { secret: "" };
    try {
      onChanged(await apiPost<DdnsView>(`${DDNS_PATH}/secret/set`, request));
      setDraft((current) => ({ ...current, secret: "" }));
      setRevision((current) => current + 1);
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  const askForget = () => {
    confirm.ask({
      title: t("ui.overlay.ddns_secret_forget_title", {
        name: t(PROVIDER_SECRET_KEYS[view.provider]),
      }),
      body: t("ui.overlay.ddns_secret_forget_body"),
      confirmLabel: t("ui.overlay.setup_key_forget"),
      onConfirm: () => void forget(),
    });
  };

  const change = (patch: Partial<DdnsDraft>) => {
    setError(null);
    setDraft((current) => ({ ...current, ...patch }));
  };

  const apply = async () => {
    setIsBusy(true);
    setError(null);
    const request: DdnsSetRequest = {
      provider: draft.provider,
      zone: draft.zone,
      subdomain: draft.subdomain.trim(),
      hostname: draft.hostname.trim(),
      public_port: Number(draft.publicPort),
      is_ipv4_enabled: draft.isIpv4Enabled,
      is_ipv6_enabled: draft.isIpv6Enabled,
      key_id: draft.keyId.trim(),
      secret: draft.secret.trim(),
    };
    try {
      onChanged(await apiPost<DdnsView>(`${DDNS_PATH}/set`, request));
      setDraft((current) => ({ ...current, secret: "" }));
      setRevision((current) => current + 1);
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  const isProviderKept = draft.provider === view.provider;
  const keyIdKey = PROVIDER_KEY_ID_KEYS[draft.provider];

  return (
    <section
      className={`settings_group ${isDirty ? "settings_group--dirty" : ""}`}
    >
      <div className="settings_group_title">
        <h2>{t("ui.overlay.settings_title")}</h2>
      </div>
      <div className="relay_fields">
        <Picker
          options={PROVIDERS.map((provider) => ({
            id: provider,
            name: t(PROVIDER_KEYS[provider]),
          }))}
          value={draft.provider}
          onChange={(id) => {
            const provider = id as DdnsProvider;
            change({
              provider,
              keyId: provider === view.provider ? view.key_id : "",
              secret: "",
              zone: provider === view.provider ? view.zone : "",
              subdomain: HOSTNAME_PROVIDERS.includes(provider)
                ? ""
                : draft.subdomain,
              hostname: provider === view.provider ? view.hostname : "",
            });
            setRevision((current) => current + 1);
          }}
          label={t("ui.overlay.ddns_provider")}
          isDisabled={isBusy}
        />
        <label className="field">
          <span className="field_label">
            {t("ui.overlay.ddns_public_port")}
          </span>
          <input
            className="input"
            inputMode="numeric"
            value={draft.publicPort}
            onChange={(event) => {
              change({ publicPort: event.target.value });
            }}
          />
        </label>
      </div>
      {keyIdKey !== null && (
        <div className="relay_fields">
          <label className="field">
            <span className="field_label">{t(keyIdKey)}</span>
            <input
              className="input"
              value={draft.keyId}
              spellCheck={false}
              autoComplete="off"
              onChange={(event) => {
                change({ keyId: event.target.value });
              }}
            />
          </label>
        </div>
      )}
      <KeptSecretRow
        key={`${draft.provider}-${revision}`}
        label={t(PROVIDER_SECRET_KEYS[draft.provider])}
        isKept={isProviderKept && view.has_secret}
        value={draft.secret}
        onChange={(value) => {
          change({ secret: value });
        }}
        onForget={askForget}
        isBusy={isBusy}
      />
      {HOSTNAME_PROVIDERS.includes(draft.provider) ? (
        <div className="relay_fields">
          <label className="field">
            <span className="field_label">{t("ui.overlay.ddns_hostname")}</span>
            <input
              className="input"
              value={draft.hostname}
              spellCheck={false}
              autoComplete="off"
              placeholder={HOSTNAME_PLACEHOLDER}
              onChange={(event) => {
                change({ hostname: event.target.value });
              }}
            />
          </label>
        </div>
      ) : (
        <HostnameFields
          zones={isProviderKept ? view.zones : []}
          zone={draft.zone}
          subdomain={draft.subdomain}
          onZoneChange={(zone) => {
            change({ zone });
          }}
          onSubdomainChange={(subdomain) => {
            change({ subdomain });
          }}
          emptyText={t("ui.overlay.ddns_zone_empty")}
          refusal={
            isProviderKept && view.is_zone_list_refused
              ? t(`ui.overlay.ddns_zone_list_refused_${view.provider}`)
              : null
          }
          isApexAllowed
          isDisabled={isBusy}
        />
      )}
      <ToggleSwitch
        isOn={draft.isIpv4Enabled}
        label={t("ui.overlay.ddns_ipv4")}
        isDisabled={isBusy}
        onChange={(isOn) => {
          change({ isIpv4Enabled: isOn });
        }}
      />
      <ToggleSwitch
        isOn={draft.isIpv6Enabled}
        label={t("ui.overlay.ddns_ipv6")}
        isDisabled={isBusy}
        onChange={(isOn) => {
          change({ isIpv6Enabled: isOn });
        }}
      />
      <ApplyBar
        isDirty={isDirty}
        isBusy={isBusy}
        label={t("ui.overlay.ddns_apply")}
        hint={t("ui.overlay.ddns_apply_hint")}
        error={error}
        onReset={() => {
          setError(null);
          reset();
          setRevision((current) => current + 1);
        }}
        onApply={() => void apply()}
      />
      {confirm.modal}
    </section>
  );
}
