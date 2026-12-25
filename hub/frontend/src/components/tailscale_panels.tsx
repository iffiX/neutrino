import { useEffect, useRef, useState } from "react";

import { ApplyBar } from "./apply_bar";
import { ErrorPanel } from "./error_panel";
import { Icon } from "./icon";
import { KeptSecretRow } from "./kept_secret_row";
import { OverlayPeers } from "./overlay_peers";
import { OverlayRoutesPanel } from "./overlay_routes_panel";
import type { OverlayPeerRow } from "./overlay_peers";
import { OverlayTopology } from "./overlay_topology";
import { StatusDot } from "./status_dot";
import { apiPost, describeError } from "../api_client";
import { copyText } from "../copy_text";
import { formatDuration } from "../format_duration";
import { t, useLanguage } from "../i18n";
import { useApiResource } from "../use_api_resource";
import { useConfirm } from "../use_confirm";
import { useDraft } from "../use_draft";
import { HUB_EVENT_CONFIG } from "../use_hub_events";
import type {
  DevicesResponse,
  TailscaleOAuthSetRequest,
  TailscalePeer,
  TailscaleSecretSetRequest,
  TailscaleState,
  TailscaleView,
} from "../api_types";

import "./netbird_card.css";
import "./relay_panels.css";

/**
 * Tailscale's section on the Access page, in NetBird's order: the topology,
 * the settings with the OAuth client the hub joins with and makes each
 * client's one-time key with, the LAN routes to approve, and the peers.
 */

const TAILSCALE_PATH = "/hub/overlay/tailscale";

/** The product's own name, which is the same in every language. */
const TAILSCALE_PRODUCT_NAME = "Tailscale";

const TAILSCALE_CONSOLE_URL = "https://login.tailscale.com/admin";

// The card's switch and the section's own writes move its file.
const TAILSCALE_INVALIDATE_ON = [
  { type: HUB_EVENT_CONFIG, key: "overlay/tailscale.json" },
];

/** How often the view is read; peers come and go on their own. */
const TAILSCALE_RELOAD_MS = 10000;

const TAILSCALE_SECRET_PLACEHOLDER = "tskey-client-…";
const TAILSCALE_TAG_PLACEHOLDER = "tag:neutrino";

const COPIED_MS = 1600;

/** The badge beside the name: NetBird's word where the state is the same,
 * Tailscale's own where it has no match. */
const STATE_BADGES: Record<
  TailscaleState,
  { tone: string; key: string; isPulsing: boolean }
> = {
  disabled: { tone: "", key: "ui.overlay.badge_idle", isPulsing: false },
  not_configured: {
    tone: "badge--warn",
    key: "ui.overlay.badge_not_joined",
    isPulsing: false,
  },
  vault_locked: {
    tone: "badge--error",
    key: "state.tailscale_vault_locked",
    isPulsing: false,
  },
  connecting: {
    tone: "badge--warn",
    key: "ui.overlay.badge_connecting",
    isPulsing: true,
  },
  connected: {
    tone: "badge--ok",
    key: "ui.overlay.badge_connected",
    isPulsing: false,
  },
  oauth_refused: {
    tone: "badge--error",
    key: "state.tailscale_oauth_refused",
    isPulsing: false,
  },
  tag_refused: {
    tone: "badge--error",
    key: "state.tailscale_tag_refused",
    isPulsing: false,
  },
  unreachable: {
    tone: "badge--error",
    key: "state.tailscale_unreachable",
    isPulsing: false,
  },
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
  const devices = useApiResource<DevicesResponse>("/hub/device");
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

  const badge = STATE_BADGES[view.state];
  const isJoined = view.address !== "";
  const peers = view.peers.map(tailscaleRow);

  return (
    <>
      <div className="overlay_product_header">
        <div className="page_title_row">
          <h2>{TAILSCALE_PRODUCT_NAME}</h2>
          <span className={`badge ${badge.tone}`.trim()}>
            {badge.isPulsing && <StatusDot tone="warn" isPulsing />}
            {t(badge.key)}
          </span>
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

      {view.last_error !== "" && (
        <div className="notice notice--error">
          <Icon name="alert" size={15} />
          <div className="notice_body">{view.last_error}</div>
        </div>
      )}

      {isJoined && (
        <section className="settings_group">
          <div className="settings_group_title">
            <h2>{t("ui.overlay.topology_title")}</h2>
          </div>
          <OverlayTopology
            laneTitle={t("ui.overlay.topology_lane_tailscale")}
            selfName={view.fqdn}
            selfAddress={view.address}
            subnets={view.lan_subnets}
            peers={peers}
            devices={devices.data?.devices ?? []}
          />
        </section>
      )}

      <TailscaleSettingsPanel
        view={view}
        onChanged={resource.setData}
        onReload={resource.reload}
      />
      <TailscaleRoutesPanel view={view} onChanged={resource.setData} />

      <section className="settings_group">
        <div className="settings_group_title">
          <h2>{t("ui.overlay.peers_title")}</h2>
          <span className="badge">
            <StatusDot tone="ok" isPulsing />
            {t("state.live")}
          </span>
        </div>
        <OverlayPeers
          peers={peers}
          emptyHint={t("ui.overlay.tailscale_peers_empty")}
        />
      </section>
    </>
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

interface TailscaleSettingsPanelProps {
  view: TailscaleView;
  onChanged: (view: TailscaleView) => void;
  onReload: () => void;
}

/**
 * Where the hub stands on the tailnet, then the OAuth client it joins with:
 * the client ID, the tag and the secret, saved by the panel's apply bar.
 * **Leave** in the title takes the hub off the tailnet and forgets the
 * client.
 */
function TailscaleSettingsPanel({
  view,
  onChanged,
  onReload,
}: TailscaleSettingsPanelProps) {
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

  const isJoined = view.address !== "";
  const isComplete =
    draft.clientId.trim() !== "" &&
    draft.tag.trim() !== "" &&
    (view.has_client_secret || draft.clientSecret.trim() !== "");

  const change = (patch: Partial<OAuthDraft>) => {
    setError(null);
    setDraft((current) => ({ ...current, ...patch }));
  };

  const send = async (path: string, request: object) => {
    setIsBusy(true);
    setError(null);
    try {
      onChanged(
        await apiPost<TailscaleView>(`${TAILSCALE_PATH}/${path}`, request),
      );
      setDraft((current) => ({ ...current, clientSecret: "" }));
      setRevision((current) => current + 1);
    } catch (cause: unknown) {
      setError(describeError(cause));
      onReload();
    } finally {
      setIsBusy(false);
    }
  };

  const save = () => {
    const request: TailscaleOAuthSetRequest = {
      client_id: draft.clientId.trim(),
      client_secret: draft.clientSecret.trim(),
      tag: draft.tag.trim(),
    };
    void send("oauth/set", request);
  };

  const askLeave = () => {
    confirm.ask({
      title: t("ui.overlay.tailscale_leave_title"),
      body: t("ui.overlay.tailscale_leave_body"),
      confirmLabel: t("ui.overlay.leave"),
      onConfirm: () => void send("leave", {}),
    });
  };

  const askForgetSecret = () => {
    const request: TailscaleSecretSetRequest = { client_secret: "" };
    confirm.ask({
      title: t("ui.overlay.tailscale_secret_forget_title"),
      body: t("ui.overlay.tailscale_secret_forget_body"),
      confirmLabel: t("ui.overlay.setup_key_forget"),
      onConfirm: () => void send("client_secret/set", request),
    });
  };

  return (
    <section
      className={`settings_group ${isDirty ? "settings_group--dirty" : ""}`}
    >
      <div className="settings_group_title">
        <h2>{t("ui.overlay.settings_title")}</h2>
        {view.client_id !== "" && (
          <button
            type="button"
            className="button button--small button--danger netbird_reconfigure"
            disabled={isBusy}
            onClick={askLeave}
          >
            {t("ui.overlay.leave")}
          </button>
        )}
      </div>
      {isJoined && (
        <div className="netbird_identity">
          <div className="netbird_fact">
            <span className="field_label">{t("ui.overlay.address_label")}</span>
            <span className="netbird_fact_value">{view.address}</span>
          </div>
          <div className="netbird_fact">
            <span className="field_label">{t("ui.overlay.name_label")}</span>
            <span className="netbird_fact_value">{view.fqdn || "—"}</span>
          </div>
          <div className="netbird_fact">
            <span className="field_label">
              {t("ui.overlay.management_label")}
            </span>
            <span className="netbird_fact_value">{TAILSCALE_CONSOLE_URL}</span>
          </div>
        </div>
      )}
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
        onForget={view.has_client_secret ? askForgetSecret : undefined}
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
        onApply={save}
      />
      {confirm.modal}
    </section>
  );
}

interface TailscaleRoutesPanelProps {
  view: TailscaleView;
  onChanged: (view: TailscaleView) => void;
}

/** The served networks as chips to copy, where Tailscale approves them, and
 * the routes switch. */
function TailscaleRoutesPanel({ view, onChanged }: TailscaleRoutesPanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const [copied, setCopied] = useState<string | null>(null);

  const copy = (subnet: string) => {
    void copyText(subnet);
    setCopied(subnet);
    window.setTimeout(() => {
      setCopied(null);
    }, COPIED_MS);
  };

  return (
    <OverlayRoutesPanel
      path={TAILSCALE_PATH}
      routes={view.routes}
      returnKey="ui.overlay.routes_return_console"
      onApplied={onChanged}
    >
      <p className="field_hint">{t("ui.overlay.tailscale_routes_hint")}</p>
      <div className="netbird_subnets">
        {view.lan_subnets.map((subnet) => (
          <button
            key={subnet}
            type="button"
            className="netbird_subnet_chip"
            title={t("ui.overlay.copy")}
            onClick={() => {
              copy(subnet);
            }}
          >
            {subnet}
            <Icon name={copied === subnet ? "check" : "link"} size={12} />
          </button>
        ))}
        {view.lan_subnets.length === 0 && (
          <span className="field_hint">{t("ui.overlay.routes_empty")}</span>
        )}
      </div>
    </OverlayRoutesPanel>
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
