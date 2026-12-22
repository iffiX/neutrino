import { useEffect, useRef, useState } from "react";

import { ApplyBar } from "./apply_bar";
import { ErrorPanel } from "./error_panel";
import { KeptSecretRow } from "./kept_secret_row";
import { StatusDot } from "./status_dot";
import type { StatusTone } from "./status_dot";
import { ToggleSwitch } from "./toggle_switch";
import { apiPost, describeError } from "../api_client";
import { t, useLanguage } from "../i18n";
import { useApiResource } from "../use_api_resource";
import { useConfirm } from "../use_confirm";
import { useDraft } from "../use_draft";
import { HUB_EVENT_CONFIG } from "../use_hub_events";
import type {
  FrpsSetRequest,
  FrpsState,
  FrpsTokenSetRequest,
  FrpsView,
} from "../api_types";

import "./relay_panels.css";

/**
 * The own frp server: frpc on the hub holds a connection to the person's
 * frps, which forwards its public port to the hub. A status panel reads
 * where it stands, and a settings panel with its own apply bar stores the
 * server, its token and the ports.
 */

const FRPS_PATH = "/hub/overlay/frps";

// The card's switch and the section's own writes move its file.
const FRPS_INVALIDATE_ON = [
  { type: HUB_EVENT_CONFIG, key: "overlay/frps.json" },
];

/** How often the status is read; the check runs on the hub's own clock. */
const FRPS_RELOAD_MS = 10000;

const FRPS_HOST_PLACEHOLDER = "frp.example.net";
const FRPS_TOKEN_PLACEHOLDER = "auth.token";

const STATE_TONES: Record<FrpsState, StatusTone> = {
  disabled: "idle",
  not_configured: "idle",
  vault_locked: "error",
  loopback_port_taken: "error",
  connecting: "warn",
  connected: "ok",
  proxy_refused: "error",
  port_closed: "error",
  login_failed: "error",
  unreachable: "error",
};

interface FrpsSectionProps {
  /** Called when the state moves, so the page's card, whose "active" is the
   * state `connected`, is read again at the same moment. */
  onStateChange?: (state: FrpsState) => void;
}

export function FrpsSection({ onStateChange }: FrpsSectionProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const resource = useApiResource<FrpsView>(FRPS_PATH, {
    invalidateOn: FRPS_INVALIDATE_ON,
  });
  const view = resource.data;
  const state = view?.state ?? null;
  const onStateChangeRef = useRef(onStateChange);
  onStateChangeRef.current = onStateChange;
  const seenStateRef = useRef<FrpsState | null>(null);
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
    }, FRPS_RELOAD_MS);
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
          <h2>{t("ui.overlay.frps_title")}</h2>
        </div>
      </div>
      <FrpsStatusPanel view={view} />
      <FrpsSettingsPanel view={view} onChanged={resource.setData} />
    </>
  );
}

interface FrpsStatusPanelProps {
  view: FrpsView;
}

/** Where the way in stands, and the address it adds. */
function FrpsStatusPanel({ view }: FrpsStatusPanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  return (
    <section className="settings_group">
      <div className="settings_group_title">
        <h2>{t("ui.overlay.frp_status_title")}</h2>
        <span className="badge">
          <StatusDot tone={STATE_TONES[view.state]} />
          {t(`state.frp_${view.state}`)}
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
      </div>
    </section>
  );
}

/** The settings as the form edits them; the ports stay text until applied,
 * and the token stays empty until a new one is typed. */
interface FrpsDraft {
  host: string;
  serverPort: string;
  token: string;
  publicPort: string;
  isTlsEnabled: boolean;
}

function draftOf(view: FrpsView): FrpsDraft {
  return {
    host: view.host,
    serverPort: String(view.server_port),
    token: "",
    publicPort: String(view.public_port),
    isTlsEnabled: view.is_tls_enabled,
  };
}

interface FrpsSettingsPanelProps {
  view: FrpsView;
  onChanged: (view: FrpsView) => void;
}

/** Where frpc goes: the server, its token, the ports and TLS. */
function FrpsSettingsPanel({ view, onChanged }: FrpsSettingsPanelProps) {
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
    const request: FrpsTokenSetRequest = { token: "" };
    try {
      onChanged(await apiPost<FrpsView>(`${FRPS_PATH}/token/set`, request));
      setRevision((current) => current + 1);
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  const askForgetToken = () => {
    confirm.ask({
      title: t("ui.overlay.frps_token_forget_title"),
      body: t("ui.overlay.frps_token_forget_body"),
      confirmLabel: t("ui.overlay.setup_key_forget"),
      onConfirm: () => void forgetToken(),
    });
  };

  const change = (patch: Partial<FrpsDraft>) => {
    setError(null);
    setDraft((current) => ({ ...current, ...patch }));
  };

  const apply = async () => {
    setIsBusy(true);
    setError(null);
    const request: FrpsSetRequest = {
      host: draft.host.trim(),
      server_port: Number(draft.serverPort),
      token: draft.token.trim(),
      public_port: Number(draft.publicPort),
      is_tls_enabled: draft.isTlsEnabled,
    };
    try {
      onChanged(await apiPost<FrpsView>(`${FRPS_PATH}/set`, request));
      setDraft((current) => ({ ...current, token: "" }));
      setRevision((current) => current + 1);
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  return (
    <section
      className={`settings_group ${isDirty ? "settings_group--dirty" : ""}`}
    >
      <div className="settings_group_title">
        <h2>{t("ui.overlay.settings_title")}</h2>
      </div>
      <div className="relay_fields">
        <label className="field">
          <span className="field_label">{t("ui.overlay.frps_host")}</span>
          <input
            className="input"
            value={draft.host}
            spellCheck={false}
            placeholder={FRPS_HOST_PLACEHOLDER}
            onChange={(event) => {
              change({ host: event.target.value });
            }}
          />
        </label>
        <label className="field">
          <span className="field_label">
            {t("ui.overlay.frps_server_port")}
          </span>
          <input
            className="input"
            inputMode="numeric"
            value={draft.serverPort}
            onChange={(event) => {
              change({ serverPort: event.target.value });
            }}
          />
        </label>
        <label className="field">
          <span className="field_label">
            {t("ui.overlay.frps_public_port")}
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
      <KeptSecretRow
        key={revision}
        label={t("ui.overlay.frps_token")}
        isKept={view.has_token}
        value={draft.token}
        onChange={(value) => {
          change({ token: value });
        }}
        placeholder={FRPS_TOKEN_PLACEHOLDER}
        onForget={askForgetToken}
        isBusy={isBusy}
      />
      <ToggleSwitch
        isOn={draft.isTlsEnabled}
        label={t("ui.overlay.frps_tls")}
        description={t("ui.overlay.frps_tls_description")}
        isDisabled={isBusy}
        onChange={(isOn) => {
          change({ isTlsEnabled: isOn });
        }}
      />
      <ApplyBar
        isDirty={isDirty}
        isBusy={isBusy}
        label={t("ui.overlay.frps_apply")}
        hint={t("ui.overlay.frps_apply_hint")}
        warning={
          view.state === "connected"
            ? t("ui.overlay.frps_apply_warning")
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
