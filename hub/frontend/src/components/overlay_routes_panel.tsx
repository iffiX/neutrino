import { useState } from "react";
import type { ReactNode } from "react";

import { ApplyBar } from "./apply_bar";
import { Icon } from "./icon";
import { ToggleSwitch } from "./toggle_switch";
import { apiPost, describeError } from "../api_client";
import { t, useLanguage } from "../i18n";
import { useDraft } from "../use_draft";
import type { OverlayRoutesSetRequest, OverlayRoutesView } from "../api_types";

import "./overlay_routes_panel.css";

/**
 * A virtual network's LAN routes panel: what the hub offers on it, then the
 * switch that tries to accept the routes the network offers, what the last
 * read of them gave, and the panel's apply bar.
 */

function routesSwitchOf(routes: OverlayRoutesView): boolean {
  return routes.is_routes_accepted;
}

interface OverlayRoutesPanelProps<V> {
  /** The engine's read, whose `route/set` writes the switch. */
  path: string;
  routes: OverlayRoutesView;
  /** The sentence on how a held route comes back. */
  returnKey: string;
  /** What applying interrupts, or nothing. */
  warning?: string;
  onApplied: (view: V) => void;
  /** What the hub offers on this network, above the switch. */
  children?: ReactNode;
}

export function OverlayRoutesPanel<V>({
  path,
  routes,
  returnKey,
  warning,
  onApplied,
  children,
}: OverlayRoutesPanelProps<V>) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const { draft, setDraft, isDirty, reset } = useDraft(routes, routesSwitchOf);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isOn = draft ?? routes.is_routes_accepted;

  const apply = async () => {
    setIsBusy(true);
    setError(null);
    const request: OverlayRoutesSetRequest = { is_routes_accepted: isOn };
    try {
      onApplied(await apiPost<V>(`${path}/route/set`, request));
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
        <h2>{t("ui.overlay.routes_title")}</h2>
      </div>
      {children}
      <ToggleSwitch
        isOn={isOn}
        onChange={(next) => {
          setError(null);
          setDraft(next);
        }}
        label={t("ui.overlay.routes_accept")}
        description={t("ui.overlay.routes_accept_description")}
      />
      <RoutesOutcome routes={routes} returnKey={returnKey} />
      <ApplyBar
        isDirty={isDirty}
        isBusy={isBusy}
        label={t("ui.overlay.routes_apply")}
        hint={t("ui.overlay.routes_apply_hint")}
        warning={warning}
        error={error}
        onReset={() => {
          setError(null);
          reset();
        }}
        onApply={() => void apply()}
      />
    </section>
  );
}

interface RoutesOutcomeProps {
  routes: OverlayRoutesView;
  returnKey: string;
}

/** The routes taken, or each route that holds them all back. */
function RoutesOutcome({ routes, returnKey }: RoutesOutcomeProps) {
  if (routes.state === "held") {
    return (
      <div className="notice notice--error">
        <Icon name="alert" size={15} />
        <div className="notice_body">
          <strong>{t("ui.overlay.routes_held")}</strong>
          {routes.overlaps.map((overlap) => (
            <div key={`${overlap.route}-${overlap.network}`}>
              {t("ui.overlay.routes_overlap", {
                route: overlap.route,
                name: overlap.name,
                network: overlap.network,
              })}
            </div>
          ))}
          <div>{t(returnKey)}</div>
        </div>
      </div>
    );
  }
  if (routes.state === "unread") {
    return <p className="field_hint">{t("ui.overlay.routes_unread")}</p>;
  }
  if (routes.state !== "accepted") {
    return null;
  }
  if (routes.accepted.length === 0) {
    return <p className="field_hint">{t("ui.overlay.routes_offered_none")}</p>;
  }
  return (
    <div className="overlay_routes_accepted">
      <span className="field_label">{t("ui.overlay.routes_accepted")}</span>
      <div className="overlay_routes_list">
        {routes.accepted.map((route) => (
          <span key={route} className="overlay_route_chip">
            {route}
          </span>
        ))}
      </div>
    </div>
  );
}
