import { useEffect, useRef, useState } from "react";

import { ApplyBar } from "./apply_bar";
import { ErrorPanel } from "./error_panel";
import { Icon } from "./icon";
import { KeptSecretRow } from "./kept_secret_row";
import { OverlayPeers } from "./overlay_peers";
import type { OverlayPeerRow } from "./overlay_peers";
import { StatusDot } from "./status_dot";
import type { StatusTone } from "./status_dot";
import { apiPost, describeError } from "../api_client";
import { formatDuration } from "../format_duration";
import { t, useLanguage } from "../i18n";
import { useApiResource } from "../use_api_resource";
import { useConfirm } from "../use_confirm";
import { useDraft } from "../use_draft";
import { HUB_EVENT_CONFIG } from "../use_hub_events";
import type {
  TailscaleOAuthSetRequest,
  TailscalePeer,
  TailscaleState,
  TailscaleView,
} from "../api_types";

import "./relay_panels.css";
import "./frp_panels.css";

/**
 * Tailscale: the hub joins the person's tailnet as a device tagged by their
 * OAuth client. A status panel reads where it stands, a panel with its own
 * apply bar keeps the OAuth client, and the tailnet's peers follow.
 */

const TAILSCALE_PATH = "/hub/overlay/tailscale";

/** The product's own name, which is the same in every language. */
const TAILSCALE_PRODUCT_NAME = "Tailscale";

const TAILSCALE_CONSOLE_URL = "https://login.tailscale.com/admin";

// The card's switch and the section's own writes move its file.
const TAILSCALE_INVALIDATE_ON = [
  { type: HUB_EVENT_CONFIG, key: "overlay/tailscale.json" },
];

/** How often the status is read; peers come and go on their own. */
const TAILSCALE_RELOAD_MS = 10000;

const TAILSCALE_SECRET_PLACEHOLDER = "tskey-client-…";
const TAILSCALE_TAG_PLACEHOLDER = "tag:neutrino";

const STATE_TONES: Record<TailscaleState, StatusTone> = {
  disabled: "idle",
  not_configured: "idle",
  vault_locked: "error",
  connecting: "warn",
  connected: "ok",
  oauth_refused: "error",
  tag_refused: "error",
  unreachable: "error",
};

interface TailscaleSectionProps {
  /** Called when the state moves, so the page's card, whose "active" is the
   * state `connected`, is read again at the same moment. */
  onStateChange?: (state: TailscaleState) => void;
}

export function TailscaleSection({ onStateChange }: TailscaleSectionProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const resource = useApiResource<TailscaleView>(TAILSCALE_PATH, {
    invalidateOn: TAILSCALE_INVALIDATE_ON,
  });
  const view = resource.data;
  const state = view?.state ?? null;
  const onStateChangeRef = useRef(onStateChange);
  onStateChangeRef.current = onStateChange;
  const seenStateRef = useRef<TailscaleState | null>(null);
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
    }, TAILSCALE_RELOAD_MS);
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
          <h2>{TAILSCALE_PRODUCT_NAME}</h2>
          {view.version !== "" && (
            <span className="badge">v{view.version}</span>
          )}
        </div>
        <div className="page_actions">
          <a
            className="button button--primary"
            href={TAILSCALE_CONSOLE_URL}
            target="_blank"
            rel="noreferrer"
          >
            <Icon name="link" size={14} />
            {t("ui.overlay.open_console")}
          </a>
        </div>
      </div>
      <TailscaleStatusPanel view={view} />
      <TailscaleOAuthPanel view={view} onChanged={resource.setData} />
      <TailscalePeersPanel view={view} />
    </>
  );
}

interface TailscalePanelProps {
  view: TailscaleView;
}

/** Where the hub stands on the tailnet: the state, its name and address. */
function TailscaleStatusPanel({ view }: TailscalePanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  return (
    <section className="settings_group">
      <div className="settings_group_title">
        <h2>{t("ui.overlay.tailscale_status_title")}</h2>
        <span className="badge">
          <StatusDot tone={STATE_TONES[view.state]} />
          {t(`state.tailscale_${view.state}`)}
        </span>
      </div>
      {view.last_error !== "" && (
        <p className="relay_error">{view.last_error}</p>
      )}
      <div className="relay_facts">
        <div className="relay_fact">
          <span className="field_label">{t("ui.overlay.name_label")}</span>
          <span className="relay_fact_value">{view.fqdn || "—"}</span>
        </div>
        <div className="relay_fact">
          <span className="field_label">{t("ui.overlay.address_label")}</span>
          <span className="relay_fact_value">{view.address || "—"}</span>
        </div>
        <div className="relay_fact">
          <span className="field_label">{t("ui.overlay.tailscale_tag")}</span>
          <span className="relay_fact_value">{view.tag || "—"}</span>
        </div>
      </div>
    </section>
  );
}

/** The OAuth client as the form edits it; the secret stays empty until a
 * new one is typed. */
interface OAuthDraft {
  clientId: string;
  clientSecret: string;
  tag: string;
}

function oauthDraftOf(view: TailscaleView): OAuthDraft {
  return { clientId: view.client_id, clientSecret: "", tag: view.tag };
}

interface TailscaleOAuthPanelProps {
  view: TailscaleView;
  onChanged: (view: TailscaleView) => void;
}

/** The OAuth client the hub joins with and makes each client's key with. */
function TailscaleOAuthPanel({ view, onChanged }: TailscaleOAuthPanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const confirm = useConfirm();
  const { draft, setDraft, isDirty, reset } = useDraft(view, oauthDraftOf);
  const [revision, setRevision] = useState(0);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (draft === null) {
    return null;
  }

  const isStored = view.client_id !== "";
  const isComplete =
    draft.clientId.trim() !== "" &&
    draft.tag.trim() !== "" &&
    (view.has_client_secret || draft.clientSecret.trim() !== "");

  const change = (patch: Partial<OAuthDraft>) => {
    setError(null);
    setDraft((current) => ({ ...current, ...patch }));
  };

  const store = async (request: TailscaleOAuthSetRequest) => {
    setIsBusy(true);
    setError(null);
    try {
      onChanged(
        await apiPost<TailscaleView>(`${TAILSCALE_PATH}/oauth/set`, request),
      );
      setDraft((current) => ({ ...current, clientSecret: "" }));
      setRevision((current) => current + 1);
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  const askForget = () => {
    confirm.ask({
      title: t("ui.overlay.tailscale_oauth_forget"),
      body:
        view.state === "connected"
          ? t("ui.overlay.tailscale_apply_warning")
          : "",
      confirmLabel: t("ui.overlay.tailscale_oauth_forget"),
      onConfirm: () =>
        void store({ client_id: "", client_secret: "", tag: "" }),
    });
  };

  return (
    <section
      className={`settings_group ${isDirty ? "settings_group--dirty" : ""}`}
    >
      <div className="settings_group_title">
        <h2>{t("ui.overlay.tailscale_oauth_title")}</h2>
        {isStored && (
          <button
            type="button"
            className="button button--small button--danger frp_header_action"
            disabled={isBusy}
            onClick={askForget}
          >
            {t("ui.overlay.tailscale_oauth_forget")}
          </button>
        )}
      </div>
      <div className="relay_fields">
        <label className="field">
          <span className="field_label">
            {t("ui.overlay.tailscale_client_id")}
          </span>
          <input
            className="input"
            value={draft.clientId}
            spellCheck={false}
            onChange={(event) => {
              change({ clientId: event.target.value });
            }}
          />
        </label>
        <label className="field">
          <span className="field_label">{t("ui.overlay.tailscale_tag")}</span>
          <input
            className="input"
            value={draft.tag}
            spellCheck={false}
            placeholder={TAILSCALE_TAG_PLACEHOLDER}
            onChange={(event) => {
              change({ tag: event.target.value });
            }}
          />
          <span className="field_hint">
            {t("ui.overlay.tailscale_tag_hint")}
          </span>
        </label>
      </div>
      <KeptSecretRow
        key={revision}
        label={t("ui.overlay.tailscale_client_secret")}
        isKept={view.has_client_secret}
        value={draft.clientSecret}
        onChange={(value) => {
          change({ clientSecret: value });
        }}
        placeholder={TAILSCALE_SECRET_PLACEHOLDER}
        isBusy={isBusy}
      />
      <p className="field_hint">{t("ui.overlay.tailscale_oauth_hint")}</p>
      <ApplyBar
        isDirty={isDirty}
        isApplyDisabled={!isComplete}
        isBusy={isBusy}
        label={t("ui.overlay.tailscale_oauth_save")}
        hint={t("ui.overlay.tailscale_oauth_save_hint")}
        warning={
          view.state === "connected"
            ? t("ui.overlay.tailscale_apply_warning")
            : undefined
        }
        error={error}
        onReset={() => {
          setError(null);
          reset();
          setRevision((current) => current + 1);
        }}
        onApply={() =>
          void store({
            client_id: draft.clientId.trim(),
            client_secret: draft.clientSecret.trim(),
            tag: draft.tag.trim(),
          })
        }
      />
      {confirm.modal}
    </section>
  );
}

/** Who else is on the tailnet. */
function TailscalePeersPanel({ view }: TailscalePanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  return (
    <section className="settings_group">
      <div className="settings_group_title">
        <h2>{t("ui.overlay.peers_title")}</h2>
        <span className="badge">
          <StatusDot tone="ok" isPulsing />
          {t("state.live")}
        </span>
      </div>
      <OverlayPeers
        peers={view.peers.map(tailscaleRow)}
        emptyHint={t("ui.overlay.tailscale_peers_empty")}
      />
    </section>
  );
}

/** One Tailscale peer as the shared table draws it, the handshake's age as
 * its detail line. */
function tailscaleRow(peer: TailscalePeer): OverlayPeerRow {
  return {
    key: peer.fqdn,
    name: peer.fqdn,
    address: peer.address,
    link: peer.is_relayed ? "relayed" : "direct",
    detail:
      peer.last_handshake_s === null
        ? ""
        : t("ui.overlay.peer_handshake", {
            duration: formatDuration(peer.last_handshake_s),
          }),
    latencyMs: peer.latency_ms,
    lossRatio: null,
    rxBytes: peer.rx_bytes,
    txBytes: peer.tx_bytes,
    isConnected: peer.is_connected,
  };
}
