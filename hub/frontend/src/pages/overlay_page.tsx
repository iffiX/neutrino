import { useEffect, useState } from "react";

import { AccessCatalogModal } from "../components/access_catalog_modal";
import { CloudflareSection } from "../components/cloudflare_panels";
import { EasyTierSection } from "../components/easytier_panels";
import { DdnsSection } from "../components/ddns_panels";
import { ErrorPanel } from "../components/error_panel";
import { FrpSection } from "../components/frp_panels";
import { FrpsSection } from "../components/frps_panels";
import { Icon } from "../components/icon";
import { OverlayModePanel } from "../components/overlay_mode_panel";
import { OverlayRangesPanel } from "../components/overlay_ranges_panel";
import { DirectSection } from "../components/direct_panels";
import { NetbirdCard } from "../components/netbird_card";
import { RelaySection } from "../components/relay_panels";
import { TailscaleSection } from "../components/tailscale_panels";
import { t, useLanguage } from "../i18n";
import { addedKinds, isWorking } from "../overlay_kinds";
import { useApiResource } from "../use_api_resource";
import { usePageMemory } from "../use_page_memory";
import { HUB_EVENT_CONFIG } from "../use_hub_events";
import type { OverlayChoiceView } from "../api_types";

import "./overlay_page.css";

/**
 * How this box is reached from outside: the ways in the person added, which
 * of them run, and the settings of the one picked below the switches.
 */

/** The engines by the key `config/` names them. */
const PROVIDER_NETBIRD = "netbird";
const PROVIDER_EASYTIER = "easytier";
const PROVIDER_TAILSCALE = "tailscale";
const PROVIDER_RELAY = "relay";
const PROVIDER_DIRECT = "direct";
const PROVIDER_DDNS = "ddns";
const PROVIDER_FRPS = "frps";
const PROVIDER_SAKURAFRP = "sakurafrp";
const PROVIDER_OPENFRP = "openfrp";
const PROVIDER_CHMLFRP = "chmlfrp";
const PROVIDER_CLOUDFLARE = "cloudflare";

// What moves the switches: any write to the hub's own configuration.
const OVERLAY_INVALIDATE_ON = [{ type: HUB_EVENT_CONFIG }];

/** How often the switches are read; clients come and go on their own. */
const OVERLAY_RELOAD_MS = 10000;

export function OverlayPage() {
  // Redrawn when the panel's language changes.
  useLanguage();
  const resource = useApiResource<OverlayChoiceView>("/hub/overlay", {
    invalidateOn: OVERLAY_INVALIDATE_ON,
  });
  const [picked, setPicked] = usePageMemory<string>("overlay.engine", "");
  const [isCatalogOpen, setIsCatalogOpen] = useState(false);

  const reload = resource.reload;
  useEffect(() => {
    const timer = window.setInterval(() => {
      if (!document.hidden) {
        reload();
      }
    }, OVERLAY_RELOAD_MS);
    return () => {
      window.clearInterval(timer);
    };
  }, [reload]);

  const choice = resource.data;

  if (resource.error !== null && choice === null) {
    return (
      <div className="page">
        <h1>{t("ui.overlay.title")}</h1>
        <ErrorPanel message={resource.error} onRetry={resource.reload} />
      </div>
    );
  }

  if (choice === null) {
    return (
      <div className="page">
        <h1>{t("ui.overlay.title")}</h1>
        <div className="skeleton" style={{ height: 320 }} />
      </div>
    );
  }

  const added = addedKinds(choice);
  const workingCount = added.filter(isWorking).length;
  const selected =
    picked !== ""
      ? picked
      : (added.find((kind) => kind.is_enabled)?.key ??
        added[0]?.key ??
        PROVIDER_EASYTIER);
  const openCatalog = () => {
    setIsCatalogOpen(true);
  };
  const isEnabled = (key: string) =>
    added.some((kind) => kind.key === key && kind.is_enabled);

  return (
    <div className="page">
      <div className="page_header">
        <div className="page_header_text">
          <div className="page_title_row">
            <h1>{t("ui.overlay.title")}</h1>
            {added.length > 0 && (
              <span className="badge">
                {t("ui.overlay.badge", {
                  working: workingCount,
                  total: added.length,
                })}
              </span>
            )}
          </div>
        </div>
        <div className="page_actions">
          <button
            type="button"
            className="button button--primary"
            onClick={openCatalog}
          >
            <Icon name="plus" size={14} />
            {t("ui.overlay.add_access")}
          </button>
        </div>
      </div>

      {added.length === 0 ? (
        <div className="placeholder">
          <span>{t("ui.overlay.empty")}</span>
          <span className="faint">{t("ui.overlay.empty_hint")}</span>
          <button type="button" className="button" onClick={openCatalog}>
            <Icon name="plus" size={14} />
            {t("ui.overlay.add_access")}
          </button>
        </div>
      ) : (
        <OverlayModePanel
          choice={choice}
          selected={selected}
          onSelect={setPicked}
          onApplied={resource.setData}
        />
      )}

      {choice.ranges.length > 0 && (
        <OverlayRangesPanel ranges={choice.ranges} />
      )}

      {isCatalogOpen && (
        <AccessCatalogModal
          choice={choice}
          onChanged={resource.setData}
          onClose={() => {
            setIsCatalogOpen(false);
          }}
        />
      )}

      {choice.route_conflicts.length > 0 && (
        <div className="notice notice--error">
          <Icon name="alert" size={15} />
          <div className="notice_body">
            {choice.route_conflicts.map((conflict) => (
              <div key={`${conflict.code}-${conflict.params.route}`}>
                {t(`code.${conflict.code}`, conflict.params)}{" "}
                {conflict.is_withdrawn
                  ? t("ui.overlay.route_withdrawn")
                  : t("ui.overlay.route_kept")}
              </div>
            ))}
          </div>
        </div>
      )}

      {selected === PROVIDER_NETBIRD && isEnabled(PROVIDER_NETBIRD) && (
        <NetbirdCard />
      )}

      {selected === PROVIDER_EASYTIER && isEnabled(PROVIDER_EASYTIER) && (
        <EasyTierSection />
      )}

      {selected === PROVIDER_TAILSCALE && isEnabled(PROVIDER_TAILSCALE) && (
        <TailscaleSection onStateChange={reload} />
      )}

      {selected === PROVIDER_DIRECT && isEnabled(PROVIDER_DIRECT) && (
        <DirectSection />
      )}

      {selected === PROVIDER_DDNS && isEnabled(PROVIDER_DDNS) && (
        <DdnsSection onStateChange={reload} />
      )}

      {selected === PROVIDER_RELAY && isEnabled(PROVIDER_RELAY) && (
        <RelaySection onStateChange={reload} />
      )}

      {selected === PROVIDER_FRPS && isEnabled(PROVIDER_FRPS) && (
        <FrpsSection onStateChange={reload} />
      )}

      {selected === PROVIDER_SAKURAFRP && isEnabled(PROVIDER_SAKURAFRP) && (
        <FrpSection vendor="sakurafrp" onStateChange={reload} />
      )}

      {selected === PROVIDER_OPENFRP && isEnabled(PROVIDER_OPENFRP) && (
        <FrpSection vendor="openfrp" onStateChange={reload} />
      )}

      {selected === PROVIDER_CHMLFRP && isEnabled(PROVIDER_CHMLFRP) && (
        <FrpSection vendor="chmlfrp" onStateChange={reload} />
      )}

      {selected === PROVIDER_CLOUDFLARE && isEnabled(PROVIDER_CLOUDFLARE) && (
        <CloudflareSection onStateChange={reload} />
      )}
    </div>
  );
}
