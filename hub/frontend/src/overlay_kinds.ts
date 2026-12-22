import type { IconName } from "./components/icon";
import { t } from "./i18n";
import type { OverlayChoiceView, OverlayKindView } from "./api_types";

/**
 * The ways in from outside as the Access page and its catalog draw them:
 * each one's icon, its line, its name where that is a word, its technology,
 * and why it cannot be turned on.
 */

const KIND_SUMMARY_KEYS: Record<string, string> = {
  netbird: "ui.overlay.summary_netbird",
  easytier: "ui.overlay.summary_easytier",
  tailscale: "ui.overlay.summary_tailscale",
  relay: "ui.overlay.summary_relay",
  direct: "ui.overlay.summary_direct",
  ddns: "ui.overlay.summary_ddns",
  frps: "ui.overlay.summary_frps",
  sakurafrp: "ui.overlay.summary_sakurafrp",
  openfrp: "ui.overlay.summary_openfrp",
  chmlfrp: "ui.overlay.summary_chmlfrp",
  cloudflare: "ui.overlay.summary_cloudflare",
};

const KIND_ICONS: Record<string, IconName> = {
  netbird: "mesh",
  easytier: "nodes",
  tailscale: "tailscale",
  relay: "terminal",
  direct: "pass_through",
  ddns: "refresh",
  frps: "server",
  sakurafrp: "link",
  openfrp: "link",
  chmlfrp: "link",
  cloudflare: "cloud",
};

const KIND_ICON_OTHER: IconName = "mesh";

/** The ways in whose names are words rather than a product's, by key. */
const KIND_TITLE_KEYS: Record<string, string> = {
  relay: "ui.overlay.relay_title",
  direct: "ui.overlay.direct_title",
  frps: "ui.overlay.frps_title",
};

const KIND_RELAY = "relay";
const KIND_CLOUDFLARE = "cloudflare";
/** The ways in that run the carried frpc. */
const KIND_FRP = new Set(["frps", "sakurafrp", "openfrp", "chmlfrp"]);

/** The catalog's filters, each a technology with its ways in, in the
 * order the catalog draws them. */
export const KIND_TECHNOLOGIES: { id: string; keys: string[] }[] = [
  { id: "virtual_network", keys: ["netbird", "easytier", "tailscale"] },
  { id: "frp", keys: ["sakurafrp", "openfrp", "chmlfrp", "frps"] },
  { id: "ssh", keys: ["relay"] },
  { id: "direct", keys: ["direct", "ddns"] },
  { id: "cloudflare", keys: ["cloudflare"] },
];

/** The filter a way in sits under, or null for one no filter names. */
export function kindTechnology(key: string): string | null {
  return (
    KIND_TECHNOLOGIES.find((technology) => technology.keys.includes(key))?.id ??
    null
  );
}

/** The word of a technology, the catalog's filter and its card's tag. */
export function technologyWord(id: string): string {
  return t(`ui.overlay.tech_${id}`);
}

export function kindIcon(key: string): IconName {
  return KIND_ICONS[key] ?? KIND_ICON_OTHER;
}

/** A way in's one line, or null where the catalog has none. */
export function kindSummary(key: string): string | null {
  const summaryKey = KIND_SUMMARY_KEYS[key];
  return summaryKey === undefined ? null : t(summaryKey);
}

/** What a way in is called: an engine's own name, or the word for Direct,
 * the relay and the own frp server. */
export function kindTitle(kind: OverlayKindView): string {
  const titleKey = KIND_TITLE_KEYS[kind.key];
  return titleKey === undefined ? kind.title : t(titleKey);
}

/** Why this way in cannot be turned on, or null when it can. */
export function unavailableReason(kind: OverlayKindView): string | null {
  if (kind.key === KIND_RELAY) {
    return kind.is_installed ? null : t("code.relay_ssh_missing");
  }
  if (kind.key === KIND_CLOUDFLARE) {
    return kind.is_installed ? null : t("code.cloudflared_missing");
  }
  if (KIND_FRP.has(kind.key)) {
    return kind.is_installed
      ? null
      : t("code.frpc_missing", { title: kind.title });
  }
  if (!kind.is_integrated) {
    return t("ui.overlay.not_integrated");
  }
  if (!kind.is_supported) {
    return t("ui.overlay.not_supported");
  }
  return null;
}

/** The ways in the person added, in the order added. */
export function addedKinds(choice: OverlayChoiceView): OverlayKindView[] {
  return choice.added.flatMap((key) =>
    choice.kinds.filter((kind) => kind.key === key),
  );
}

/** Whether a way in runs as it should: on as applied, its state ok. */
export function isWorking(kind: OverlayKindView): boolean {
  return kind.is_enabled && kind.is_active;
}
