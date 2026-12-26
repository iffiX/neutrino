import { t } from "./i18n";

/** The capability chip's word of each capability the hub sends. A word
 * outside the table is left out of the chip. */
const CAPABILITY_KEYS: Record<string, string> = {
  cli: "ui.modules.capability_cli",
  network_app: "ui.modules.capability_network_app",
  desktop: "ui.modules.capability_desktop",
};

/** What joins the capabilities in the chip. */
const CAPABILITY_SEPARATOR = " · ";

/**
 * The capability chip's text: each capability's word, in the order the hub
 * sends them, joined by a middle dot. Empty when the table words none, and
 * then no chip shows.
 */
export function capabilityText(capabilities: string[]): string {
  return capabilities
    .map((capability) => CAPABILITY_KEYS[capability])
    .filter((key) => key !== undefined)
    .map((key) => t(key))
    .join(CAPABILITY_SEPARATOR);
}
