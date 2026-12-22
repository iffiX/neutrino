import { Picker } from "./picker";
import { t, useLanguage } from "../i18n";

/**
 * A hostname as a domain the person's DNS account holds and a name under
 * it: a picker of the domains the saved credential lists, a text field for
 * the subdomain, and the full hostname under it. Cloudflare Tunnel and DDNS
 * both take their hostname this way.
 */

/** The subdomain that names the domain itself. */
const SUBDOMAIN_APEX = "@";

const SUBDOMAIN_PLACEHOLDER = "home";

/**
 * The full hostname of a domain and a subdomain, or empty while either is
 * missing.
 *
 * Args:
 *   zone: The domain, such as `example.com`.
 *   subdomain: The name under it; `@` names the domain itself where
 *     `isApexAllowed`.
 *   isApexAllowed: Whether `@` stands for the domain itself.
 */
function fullHostname(
  zone: string,
  subdomain: string,
  isApexAllowed: boolean,
): string {
  const name = subdomain.trim();
  if (zone === "" || name === "") {
    return "";
  }
  if (name === SUBDOMAIN_APEX) {
    return isApexAllowed ? zone : "";
  }
  return `${name}.${zone}`;
}

interface HostnameFieldsProps {
  /** The domains the saved credential lists. */
  zones: string[];
  zone: string;
  subdomain: string;
  onZoneChange: (zone: string) => void;
  onSubdomainChange: (subdomain: string) => void;
  /** What the picker shows while it lists nothing. */
  emptyText: string;
  /** Why the credential cannot list domains, shown in the picker's place;
   * null while it can. */
  refusal?: string | null;
  /** Whether `@` names the domain itself. */
  isApexAllowed?: boolean;
  isDisabled?: boolean;
}

export function HostnameFields({
  zones,
  zone,
  subdomain,
  onZoneChange,
  onSubdomainChange,
  emptyText,
  refusal = null,
  isApexAllowed = false,
  isDisabled = false,
}: HostnameFieldsProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const hostname = fullHostname(zone, subdomain, isApexAllowed);
  return (
    <div className="relay_fields">
      {refusal !== null ? (
        <div className="field">
          <span className="field_label">{t("ui.overlay.hostname_zone")}</span>
          <p className="relay_error">{refusal}</p>
        </div>
      ) : (
        <Picker
          options={zones.map((each) => ({ id: each, name: each }))}
          value={zone === "" ? null : zone}
          onChange={onZoneChange}
          label={t("ui.overlay.hostname_zone")}
          emptyText={emptyText}
          isDisabled={isDisabled}
        />
      )}
      <label className="field">
        <span className="field_label">
          {t("ui.overlay.hostname_subdomain")}
        </span>
        <input
          className="input"
          value={subdomain}
          spellCheck={false}
          placeholder={SUBDOMAIN_PLACEHOLDER}
          onChange={(event) => {
            onSubdomainChange(event.target.value);
          }}
        />
        {hostname !== "" && (
          <span className="field_hint">
            {t("ui.overlay.hostname_full", { hostname })}
          </span>
        )}
      </label>
    </div>
  );
}
