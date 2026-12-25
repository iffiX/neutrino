import { t, useLanguage } from "../i18n";
import type { EasyTierMode, OverlayRangeView } from "../api_types";

import "./overlay_ranges_panel.css";

/**
 * The range of every virtual network the hub runs, each compared with the
 * hub's own networks and with every other virtual network's range.
 */

/** The words of EasyTier's two modes, as its settings name them. */
const MODE_KEYS: Record<EasyTierMode, string> = {
  manual: "ui.overlay.mode_manual",
  console: "ui.overlay.mode_console",
};

/** Where each network's range is changed, by its key and mode. */
const FIX_KEYS: Record<string, string> = {
  netbird: "ui.overlay.ranges_fix_netbird",
  "easytier/manual": "ui.overlay.ranges_fix_easytier_manual",
  "easytier/console": "ui.overlay.ranges_fix_easytier_console",
  tailscale: "ui.overlay.ranges_fix_tailscale",
};

function fixKeyOf(row: OverlayRangeView): string | undefined {
  return FIX_KEYS[row.mode === "" ? row.key : `${row.key}/${row.mode}`];
}

interface OverlayRangesPanelProps {
  ranges: OverlayRangeView[];
}

export function OverlayRangesPanel({ ranges }: OverlayRangesPanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  return (
    <section className="settings_group">
      <div className="settings_group_title">
        <h2>{t("ui.overlay.ranges_title")}</h2>
      </div>
      <div className="overlay_ranges_scroll">
        <table className="overlay_ranges">
          <thead>
            <tr>
              <th>{t("ui.overlay.ranges_network")}</th>
              <th>{t("ui.overlay.ranges_range")}</th>
              <th>{t("ui.overlay.ranges_overlap")}</th>
            </tr>
          </thead>
          <tbody>
            {ranges.map((row) => (
              <OverlayRangeRow key={row.key} row={row} />
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function OverlayRangeRow({ row }: { row: OverlayRangeView }) {
  const isOverlapping = row.overlaps.length > 0;
  const fixKey = fixKeyOf(row);
  return (
    <tr className={isOverlapping ? "overlay_range--overlap" : ""}>
      <td>
        <div className="overlay_range_name">{row.title}</div>
        {row.mode !== "" && (
          <div className="overlay_range_mode">{t(MODE_KEYS[row.mode])}</div>
        )}
      </td>
      <td className="mono">
        {row.ranges.map((range) => (
          <div key={range}>{range}</div>
        ))}
      </td>
      <td>
        {!isOverlapping ? (
          <span className="badge badge--ok">
            {t("ui.overlay.ranges_clear")}
          </span>
        ) : (
          <div className="overlay_range_overlaps">
            {row.state === "blocked" && (
              <span className="badge badge--error">
                {t("ui.overlay.ranges_blocked")}
              </span>
            )}
            {row.overlaps.map((overlap) => (
              <div key={`${overlap.range}-${overlap.network}`}>
                {t("ui.overlay.ranges_overlaps", {
                  name: overlap.name,
                  network: overlap.network,
                })}
              </div>
            ))}
            {fixKey !== undefined && (
              <div className="overlay_range_fix">{t(fixKey)}</div>
            )}
          </div>
        )}
      </td>
    </tr>
  );
}
