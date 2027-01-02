import { useState } from "react";
import type { ReactNode } from "react";

import { AiSourceRow } from "./ai_source_row";
import { DeviceGauge } from "./device_gauge";
import { Icon } from "./icon";
import { Spinner } from "./spinner";
import { StatusDot } from "./status_dot";
import { describeAccountError } from "../ai_account_errors";
import { providerLabel } from "../ai_provider_labels";
import { monthLabel } from "../ai_usage";
import { apiPost } from "../api_client";
import { formatTimeAgo } from "../format_duration";
import { t, titleText, useLanguage } from "../i18n";
import { useConfirm } from "../use_confirm";
import type { StatusTone } from "./status_dot";
import type {
  CliproxyApiAccountView,
  CliproxyApiAccountsResponse,
  CliproxyApiQuotaWindowView,
} from "../api_types";

/** The one `status` a working account reports. */
const ACCOUNT_STATUS_ACTIVE = "active";

/** A window's ring turns amber from this used percent, and red at full. */
const QUOTA_WARN_PERCENT = 80;
const QUOTA_ERROR_PERCENT = 100;

/** The word under the ring of each window the hub names. */
const WINDOW_WORD_KEYS: Record<string, string> = {
  "5h": "ui.ai.quota_5h",
  "1d": "ui.ai.quota_1d",
  "7d": "ui.ai.quota_7d",
  month: "ui.ai.quota_month",
};
/** A model's own weekly window: this, then the model's family. */
const MODEL_WEEK_PREFIX = "7d_";
/** A usage scope no model has claimed yet: this, then the scope's id. */
const MODEL_SCOPE_PREFIX = "7d_scope_";

/** What a row of an account is doing. */
type AccountAction = "refresh" | "pause" | "delete";

interface AiSourceAccountRowProps {
  value: CliproxyApiAccountView;
  /** The grip inside a merged level, null outside one. */
  grip: ReactNode;
  isBusy: boolean;
  /** A write landed, with the list it returned. */
  onChanged: (view: CliproxyApiAccountsResponse) => void;
}

/** An account's row: its limit windows, its status, and the ways to read its
 * quota, pause it and delete it. Each acts at once. */
export function AiSourceAccountRow({
  value,
  grip,
  isBusy,
  onChanged,
}: AiSourceAccountRowProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const confirm = useConfirm();
  const [pending, setPending] = useState<AccountAction | null>(null);
  const [error, setError] = useState<string | null>(null);
  const health = describeAccount(value);
  const newestSeenAt = newestSeen(value.windows);
  const isDisabled = isBusy || pending !== null;

  const write = async (path: string, action: AccountAction) => {
    setPending(action);
    setError(null);
    try {
      onChanged(
        await apiPost<CliproxyApiAccountsResponse>(path, { name: value.name }),
      );
    } catch (cause: unknown) {
      setError(describeAccountError(cause));
    } finally {
      setPending(null);
    }
  };

  const askDelete = () => {
    confirm.ask({
      title: titleText("ui.ai.account_delete_title", {
        account: accountLabel(value),
      }),
      body: t("ui.ai.account_delete_body"),
      confirmLabel: t("ui.ai.delete"),
      onConfirm: () => void write("/hub/ai/gateway/account/remove", "delete"),
    });
  };

  return (
    <AiSourceRow
      grip={grip}
      tag={providerLabel(value.provider)}
      name={accountLabel(value)}
      detail={planWords(value)}
      middle={<AccountWindows value={value} />}
      status={
        <>
          <span
            title={
              value.status_message.length > 0 ? value.status_message : undefined
            }
          >
            <StatusDot tone={health.tone} label={health.word} />
          </span>
          <span className="ai_source_counts">
            <span>{t("ui.ai.count_ok", { count: value.success_count })}</span>
            <span>·</span>
            <span
              className={
                value.failed_count > 0 ? "ai_source_counts--failed" : undefined
              }
            >
              {t("ui.ai.count_failed", { count: value.failed_count })}
            </span>
          </span>
          {newestSeenAt !== null && (
            <span className="ai_source_updated faint">
              {t("ui.ai.quota_updated", { ago: formatTimeAgo(newestSeenAt) })}
            </span>
          )}
        </>
      }
      actions={
        <>
          {value.has_quota_read && (
            <button
              type="button"
              className="button button--ghost button--small"
              disabled={isDisabled}
              onClick={() =>
                void write("/hub/ai/gateway/account/quota/scan", "refresh")
              }
            >
              {pending === "refresh" ? (
                <Spinner size={13} />
              ) : (
                <Icon name="refresh" size={13} />
              )}
              {t("ui.ai.refresh")}
            </button>
          )}
          <button
            type="button"
            className="button button--ghost button--small"
            disabled={isDisabled}
            onClick={() =>
              void write(
                value.is_disabled
                  ? "/hub/ai/gateway/account/enable"
                  : "/hub/ai/gateway/account/disable",
                "pause",
              )
            }
          >
            <span className="ai_source_pause_words">
              <span aria-hidden={value.is_disabled}>{t("ui.ai.pause")}</span>
              <span aria-hidden={!value.is_disabled}>{t("ui.ai.resume")}</span>
            </span>
          </button>
          <button
            type="button"
            className="button button--ghost button--small button--danger"
            disabled={isDisabled}
            onClick={askDelete}
          >
            <Icon name="trash" size={13} />
            {t("ui.ai.delete")}
          </button>
          {confirm.modal}
        </>
      }
      error={error}
    />
  );
}

interface AccountWindowsProps {
  value: CliproxyApiAccountView;
}

/** An account's limit windows and its incremental turns, a ring each. */
function AccountWindows({ value }: AccountWindowsProps) {
  const turns = value.thread_turns;
  if (value.windows.length === 0 && turns === null) {
    return null;
  }
  return (
    <span className="ai_source_windows">
      {value.windows.map((window) => {
        const isStarted = isWindowStarted(window);
        return (
          <span
            key={window.name}
            className="ai_source_window"
            title={
              isStarted && window.resets_at.length > 0
                ? t("ui.ai.quota_resets", {
                    time: formatMoment(window.resets_at),
                  })
                : undefined
            }
          >
            <DeviceGauge
              label={windowWord(window.name)}
              reading={isStarted ? window.used_share * 100 : 0}
              warnAt={QUOTA_WARN_PERCENT}
              errorAt={QUOTA_ERROR_PERCENT}
            />
            {!isStarted ? (
              <span className="ai_source_resets faint">
                {t("ui.ai.quota_not_started")}
              </span>
            ) : (
              window.resets_at.length > 0 && (
                <span className="ai_source_resets faint">
                  {t("ui.ai.quota_resets", {
                    time: formatShortMoment(window.resets_at),
                  })}
                </span>
              )
            )}
          </span>
        );
      })}
      {turns !== null && (
        <span
          className="ai_source_window"
          title={t("ui.ai.thread_turns_title", {
            continued: turns.continued,
            total: turns.total,
          })}
        >
          <DeviceGauge
            label={t("ui.ai.thread_turns")}
            reading={(turns.continued / turns.total) * 100}
            warnAt={Infinity}
            errorAt={Infinity}
          />
          <span className="ai_source_resets faint">
            {t("ui.ai.thread_turns_count", {
              continued: turns.continued,
              total: turns.total,
            })}
          </span>
        </span>
      )}
    </span>
  );
}

/** A Codex account's plan and the end of its subscription, empty for the
 * rest. */
function planWords(account: CliproxyApiAccountView): string {
  const words = [
    account.plan.length > 0 ? t("ui.ai.plan", { plan: account.plan }) : "",
    account.subscription_ends_at.length > 0
      ? t("ui.ai.plan_until", { date: formatDay(account.subscription_ends_at) })
      : "",
  ];
  return words.filter((word) => word.length > 0).join(" · ");
}

/** What names an account here: its label, else its email, else its file. */
function accountLabel(account: CliproxyApiAccountView): string {
  if (account.label.length > 0) {
    return account.label;
  }
  if (account.email.length > 0) {
    return account.email;
  }
  return account.name;
}

/**
 * The dot and the word one account wears.
 *
 * A paused account shows as paused before any failure, and a cooling one
 * with the time it serves again.
 */
function describeAccount(account: CliproxyApiAccountView): {
  tone: StatusTone;
  word: string;
} {
  if (account.is_disabled) {
    return { tone: "idle", word: t("state.paused") };
  }
  if (account.is_unavailable && account.next_retry_after.length > 0) {
    return {
      tone: "warn",
      word: t("ui.ai.limited_until", {
        time: formatMoment(account.next_retry_after),
      }),
    };
  }
  if (account.is_unavailable || account.status !== ACCOUNT_STATUS_ACTIVE) {
    return { tone: "error", word: t("state.unavailable") };
  }
  return { tone: "ok", word: t("state.serving") };
}

/** The word under a window's ring: its own word, an unclaimed scope's
 * week, a model's week by the model's family, else its name. */
function windowWord(name: string): string {
  const key = WINDOW_WORD_KEYS[name];
  if (key !== undefined) {
    return t(key);
  }
  if (name.startsWith(MODEL_SCOPE_PREFIX)) {
    return t("ui.ai.quota_7d_scope");
  }
  if (name.startsWith(MODEL_WEEK_PREFIX)) {
    const family = name.slice(MODEL_WEEK_PREFIX.length);
    return t("ui.ai.quota_7d_model", {
      model: family.charAt(0).toUpperCase() + family.slice(1),
    });
  }
  return name;
}

/** Whether a window has started: false for one with no reset and no use,
 * and for one whose reset has passed. */
function isWindowStarted(window: CliproxyApiQuotaWindowView): boolean {
  if (window.resets_at.length === 0) {
    return window.used_share > 0;
  }
  const resetsAt = Date.parse(window.resets_at);
  return Number.isNaN(resetsAt) || resetsAt > Date.now();
}

/** The time the newest of the windows was seen, null with none. */
function newestSeen(windows: CliproxyApiQuotaWindowView[]): string | null {
  let newest: string | null = null;
  let newestAt = Number.NEGATIVE_INFINITY;
  for (const window of windows) {
    const at = Date.parse(window.seen_at);
    if (!Number.isNaN(at) && at > newestAt) {
      newest = window.seen_at;
      newestAt = at;
    }
  }
  return newest;
}

/** A day as `Nov 26`, or the stamp itself while it will not parse. */
function formatDay(isoTimestamp: string): string {
  const parsed = Date.parse(isoTimestamp);
  if (Number.isNaN(parsed)) {
    return isoTimestamp;
  }
  const date = new Date(parsed);
  return t("ui.usage.bucket_day", {
    month: monthLabel(date.getMonth()),
    day: date.getDate(),
  });
}

/** A local clock time as `14:05` today, else its day alone as `Nov 29`. */
function formatShortMoment(isoTimestamp: string): string {
  const parsed = Date.parse(isoTimestamp);
  if (Number.isNaN(parsed)) {
    return isoTimestamp;
  }
  const date = new Date(parsed);
  return date.toDateString() === new Date().toDateString()
    ? formatHourMinute(date)
    : formatDay(isoTimestamp);
}

function formatHourMinute(date: Date): string {
  return `${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`;
}

/** A local clock time as `14:05`, after its day when that is not today. */
function formatMoment(isoTimestamp: string): string {
  const parsed = Date.parse(isoTimestamp);
  if (Number.isNaN(parsed)) {
    return isoTimestamp;
  }
  const date = new Date(parsed);
  const clock = formatHourMinute(date);
  return date.toDateString() === new Date().toDateString()
    ? clock
    : `${formatDay(isoTimestamp)} ${clock}`;
}
