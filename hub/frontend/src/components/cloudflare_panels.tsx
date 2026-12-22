import { useEffect, useRef, useState } from "react";

import { ApplyBar } from "./apply_bar";
import { ErrorPanel } from "./error_panel";
import { KeptSecretRow } from "./kept_secret_row";
import { Picker } from "./picker";
import { StatusDot } from "./status_dot";
import type { StatusTone } from "./status_dot";
import { apiPost, describeError } from "../api_client";
import { t, useLanguage } from "../i18n";
import { useApiResource } from "../use_api_resource";
import { useConfirm } from "../use_confirm";
import { useDraft } from "../use_draft";
import { HUB_EVENT_CONFIG } from "../use_hub_events";
import type {
  CloudflareSetRequest,
  CloudflareState,
  CloudflareTokenSetRequest,
  CloudflareView,
} from "../api_types";

import "./relay_panels.css";

/**
 * Cloudflare Tunnel: the hub creates a tunnel and its DNS record with the
 * person's API token, and cloudflared carries clients from Cloudflare's
 * edge to the hub. A status panel reads where it stands, and a settings
 * panel with its own apply bar stores the token and the hostname.
 */

const CLOUDFLARE_PATH = "/hub/overlay/cloudflare";

// The card's switch and the section's own writes move its file.
const CLOUDFLARE_INVALIDATE_ON = [
  { type: HUB_EVENT_CONFIG, key: "overlay/cloudflare.json" },
];

/** How often the status is read; cloudflared connects on its own clock. */
const CLOUDFLARE_RELOAD_MS = 10000;

const CLOUDFLARE_SUBDOMAIN_PLACEHOLDER = "hub";

const STATE_TONES: Record<CloudflareState, StatusTone> = {
  disabled: "idle",
  not_configured: "idle",
  vault_locked: "error",
  connecting: "warn",
  connected: "ok",
  token_refused: "error",
  hostname_taken: "error",
  failed: "error",
};

interface CloudflareSectionProps {
  /** Called when the state moves, so the page's card, whose "active" is the
   * state `connected`, is read again at the same moment. */
  onStateChange?: (state: CloudflareState) => void;
}

export function CloudflareSection({ onStateChange }: CloudflareSectionProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const resource = useApiResource<CloudflareView>(CLOUDFLARE_PATH, {
    invalidateOn: CLOUDFLARE_INVALIDATE_ON,
  });
  const view = resource.data;
  const state = view?.state ?? null;
  const onStateChangeRef = useRef(onStateChange);
  onStateChangeRef.current = onStateChange;
  const seenStateRef = useRef<CloudflareState | null>(null);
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
    }, CLOUDFLARE_RELOAD_MS);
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
          <h2>{t("ui.overlay.cloudflare_title")}</h2>
        </div>
      </div>
      <CloudflareStatusPanel view={view} />
      <CloudflareSettingsPanel view={view} onChanged={resource.setData} />
    </>
  );
}

interface CloudflareStatusPanelProps {
  view: CloudflareView;
}

/** Where the tunnel stands: the address it adds, its name, and the
 * connections cloudflared holds. */
function CloudflareStatusPanel({ view }: CloudflareStatusPanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  return (
    <section className="settings_group">
      <div className="settings_group_title">
        <h2>{t("ui.overlay.frp_status_title")}</h2>
        <span className="badge">
          <StatusDot tone={STATE_TONES[view.state]} />
          {t(`state.cloudflare_${view.state}`)}
        </span>
      </div>
      {view.last_error !== "" && (
        <p className="relay_error">{view.last_error}</p>
      )}
      <div className="relay_facts">
        <div className="relay_fact">
          <span className="field_label">{t("ui.overlay.frp_address")}</span>
          <span className="relay_fact_value">{view.url || "—"}</span>
        </div>
        <div className="relay_fact">
          <span className="field_label">
            {t("ui.overlay.cloudflare_tunnel")}
          </span>
          <span className="relay_fact_value">{view.tunnel_name || "—"}</span>
        </div>
        <div className="relay_fact">
          <span className="field_label">
            {t("ui.overlay.cloudflare_connections")}
          </span>
          <span className="relay_fact_value">
            {view.connections.length === 0
              ? "—"
              : t("ui.overlay.cloudflare_connections_value", {
                  count: String(view.connections.length),
                  locations: view.connections.join(", "),
                })}
          </span>
        </div>
      </div>
    </section>
  );
}

/** The settings as the form edits them; the token stays empty until a new
 * one is typed. */
interface CloudflareDraft {
  token: string;
  zone: string;
  subdomain: string;
}

function draftOf(view: CloudflareView): CloudflareDraft {
  return { token: "", zone: view.zone, subdomain: view.subdomain };
}

interface CloudflareSettingsPanelProps {
  view: CloudflareView;
  onChanged: (view: CloudflareView) => void;
}

/** The token, and the hostname the tunnel answers at. */
function CloudflareSettingsPanel({
  view,
  onChanged,
}: CloudflareSettingsPanelProps) {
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

  const forgetToken = async () => {
    setIsBusy(true);
    setError(null);
    const request: CloudflareTokenSetRequest = { token: "" };
    try {
      onChanged(
        await apiPost<CloudflareView>(`${CLOUDFLARE_PATH}/token/set`, request),
      );
      setDraft((current) => ({ ...current, token: "" }));
      setRevision((current) => current + 1);
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  const askForgetToken = () => {
    confirm.ask({
      title: t("ui.overlay.cloudflare_token_forget_title"),
      body: t("ui.overlay.cloudflare_token_forget_body"),
      confirmLabel: t("ui.overlay.setup_key_forget"),
      onConfirm: () => void forgetToken(),
    });
  };

  const change = (patch: Partial<CloudflareDraft>) => {
    setError(null);
    setDraft((current) => ({ ...current, ...patch }));
  };

  const apply = async () => {
    setIsBusy(true);
    setError(null);
    const request: CloudflareSetRequest = {
      token: draft.token.trim(),
      zone: draft.zone,
      subdomain: draft.subdomain.trim(),
    };
    try {
      onChanged(
        await apiPost<CloudflareView>(`${CLOUDFLARE_PATH}/set`, request),
      );
      setDraft((current) => ({ ...current, token: "" }));
      setRevision((current) => current + 1);
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  const subdomain = draft.subdomain.trim();
  const hostname =
    draft.zone !== "" && subdomain !== "" ? `${subdomain}.${draft.zone}` : "";

  return (
    <section
      className={`settings_group ${isDirty ? "settings_group--dirty" : ""}`}
    >
      <div className="settings_group_title">
        <h2>{t("ui.overlay.settings_title")}</h2>
      </div>
      <KeptSecretRow
        key={revision}
        label={t("ui.overlay.cloudflare_token")}
        isKept={view.has_token}
        value={draft.token}
        onChange={(value) => {
          change({ token: value });
        }}
        onForget={askForgetToken}
        isBusy={isBusy}
      />
      <p className="field_hint">{t("ui.overlay.cloudflare_token_hint")}</p>
      <div className="relay_fields">
        <Picker
          options={view.zones.map((zone) => ({ id: zone, name: zone }))}
          value={draft.zone === "" ? null : draft.zone}
          onChange={(id) => {
            change({ zone: id });
          }}
          label={t("ui.overlay.cloudflare_zone")}
          emptyText={t("ui.overlay.cloudflare_zone_empty")}
          isDisabled={isBusy}
        />
        <label className="field">
          <span className="field_label">
            {t("ui.overlay.cloudflare_subdomain")}
          </span>
          <input
            className="input"
            value={draft.subdomain}
            spellCheck={false}
            placeholder={CLOUDFLARE_SUBDOMAIN_PLACEHOLDER}
            onChange={(event) => {
              change({ subdomain: event.target.value });
            }}
          />
          {hostname !== "" && (
            <span className="field_hint">
              {t("ui.overlay.cloudflare_hostname", { hostname })}
            </span>
          )}
        </label>
      </div>
      <ApplyBar
        isDirty={isDirty}
        isBusy={isBusy}
        label={t("ui.overlay.cloudflare_apply")}
        hint={t("ui.overlay.cloudflare_apply_hint")}
        warning={
          view.state === "connected"
            ? t("ui.overlay.cloudflare_apply_warning")
            : undefined
        }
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
