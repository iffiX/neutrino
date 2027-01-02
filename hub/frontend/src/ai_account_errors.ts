import { providerLabel } from "./ai_provider_labels";
import { ApiError, describeError } from "./api_client";
import { t } from "./i18n";

/** The sentence keying each error code the accounts endpoints return. */
const ERROR_KEYS: Record<string, string> = {
  unknown_account: "code.unknown_account",
  login_expired: "code.login_expired",
  gateway_unreachable: "code.gateway_unreachable",
  management_key_missing: "code.management_key_missing",
};

/** Describes a failed call of an account endpoint. */
export function describeAccountError(cause: unknown): string {
  if (!(cause instanceof ApiError)) {
    return describeError(cause);
  }
  if (cause.code === "unsupported_kind") {
    const kind = readParam(cause.detail, "kind");
    if (kind.length > 0) {
      return t("code.unsupported_kind", { provider: providerLabel(kind) });
    }
  }
  if (cause.code === "quota_read_unsupported") {
    return t("code.quota_read_unsupported", {
      provider: providerLabel(readParam(cause.detail, "provider")),
    });
  }
  const key = ERROR_KEYS[cause.code];
  return key === undefined ? describeError(cause) : t(key);
}

/** One value out of an error's `params`, empty where the API sent none. */
function readParam(detail: unknown, key: string): string {
  const params = asRecord(asRecord(detail)?.params);
  const value = params?.[key];
  return typeof value === "string" ? value : "";
}

function asRecord(value: unknown): Record<string, unknown> | null {
  if (typeof value !== "object" || value === null) {
    return null;
  }
  return value as Record<string, unknown>;
}
