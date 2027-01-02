import { useCallback, useEffect, useState } from "react";

import { DialogFrame } from "./dialog_frame";
import { Icon } from "./icon";
import { StatusDot } from "./status_dot";
import { describeAccountError } from "../ai_account_errors";
import { providerLabel } from "../ai_provider_labels";
import { ApiError, apiGet, apiPost } from "../api_client";
import { copyText } from "../copy_text";
import { formatDuration } from "../format_duration";
import { t, titleText, useLanguage } from "../i18n";
import type {
  CliproxyApiLoginStartView,
  CliproxyApiLoginStateView,
} from "../api_types";

import "./ai_account_login_dialog.css";

const LOGIN_PATH = "/hub/ai/gateway/account_login";

/** A sign-in is watched while somebody waits on it; the list is not. */
const LOGIN_POLL_INTERVAL_MS = 2000;
/** How often the device-flow deadline redraws. */
const COUNTDOWN_TICK_MS = 1000;
const COPIED_CLEAR_MS = 1600;

interface AiAccountLoginDialogProps {
  /** The sign-ins this gateway build offers, in the order it listed them. */
  kinds: string[];
  /** An account landed: close, and let the list pick it up. */
  onSignedIn: () => void;
  /** Closed before it finished; the flow behind it is already cancelled. */
  onDismiss: () => void;
}

/**
 * One sign-in, from picking a service to the credential landing.
 *
 * The redirect flow keeps polling while the paste field waits, because some
 * providers hand the code back to the gateway themselves and the person then
 * has nothing to paste.
 */
export function AiAccountLoginDialog({
  kinds,
  onSignedIn,
  onDismiss,
}: AiAccountLoginDialogProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const [login, setLogin] = useState<CliproxyApiLoginStartView | null>(null);
  const [isStarting, setIsStarting] = useState(false);
  const [isFinishing, setIsFinishing] = useState(false);
  const [pasted, setPasted] = useState("");
  // How a flow ended without signing in: the words, and the gateway's own
  // reason under them when it sent one. The dialog keeps its screen.
  const [failure, setFailure] = useState<LoginFailure | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);

  const dismiss = useCallback(() => {
    if (login !== null) {
      void discardLogin(login.state);
    }
    onDismiss();
  }, [login, onDismiss]);

  // A finished flow is not asked about again, and neither is one that failed
  // or expired.
  const watchedLogin = failure === null ? login : null;
  useEffect(() => {
    if (watchedLogin === null) {
      return;
    }
    let isCancelled = false;
    const tick = async () => {
      if (document.hidden) {
        return;
      }
      try {
        const next = await apiGet<CliproxyApiLoginStateView>(LOGIN_PATH, {
          state: watchedLogin.state,
        });
        if (isCancelled) {
          return;
        }
        if (next.status === "complete") {
          onSignedIn();
        } else if (next.status === "failed") {
          setFailure(failedLogin(next));
        }
      } catch (cause: unknown) {
        if (!isCancelled && isExpired(cause)) {
          setFailure(EXPIRED_LOGIN);
        }
        // Any other failure is passing; the next tick asks again.
      }
    };
    const handle = window.setInterval(
      () => void tick(),
      LOGIN_POLL_INTERVAL_MS,
    );
    return () => {
      isCancelled = true;
      window.clearInterval(handle);
    };
  }, [watchedLogin, onSignedIn]);

  useEffect(() => {
    if (login === null || login.expires_in <= 0) {
      setSecondsLeft(null);
      return;
    }
    const deadline = Date.now() + login.expires_in * 1000;
    const update = () => {
      setSecondsLeft(Math.max(0, Math.round((deadline - Date.now()) / 1000)));
    };
    update();
    const handle = window.setInterval(update, COUNTDOWN_TICK_MS);
    return () => {
      window.clearInterval(handle);
    };
  }, [login]);

  const isPasteReady = pasted.trim().length > 0;
  const isRedirect = login !== null && login.flow === "redirect";

  const handleStart = async (kind: string) => {
    setIsStarting(true);
    setError(null);
    setFailure(null);
    setPasted("");
    try {
      setLogin(
        await apiPost<CliproxyApiLoginStartView>(
          "/hub/ai/gateway/account_login/start",
          { kind },
        ),
      );
    } catch (cause: unknown) {
      setError(describeAccountError(cause));
    } finally {
      setIsStarting(false);
    }
  };

  const handleFinish = async () => {
    if (login === null) {
      return;
    }
    setIsFinishing(true);
    setError(null);
    try {
      const next = await apiPost<CliproxyApiLoginStateView>(
        "/hub/ai/gateway/account_login/code/set",
        { state: login.state, code: pasted.trim() },
      );
      if (next.status === "complete") {
        onSignedIn();
      } else if (next.status === "failed") {
        setFailure(failedLogin(next));
      }
    } catch (cause: unknown) {
      if (isExpired(cause)) {
        setFailure(EXPIRED_LOGIN);
      } else {
        setError(describeAccountError(cause));
      }
    } finally {
      setIsFinishing(false);
    }
  };

  const handleRetry = () => {
    const kind = login?.kind ?? null;
    setFailure(null);
    setError(null);
    setLogin(null);
    setPasted("");
    if (kind !== null) {
      void handleStart(kind);
    }
  };

  return (
    <DialogFrame
      title={
        login === null
          ? t("ui.ai.add_account")
          : titleText("ui.ai.sign_in_with", {
              provider: providerLabel(login.kind),
            })
      }
      icon="key"
      onClose={dismiss}
      foot={
        <>
          <button type="button" className="button" onClick={dismiss}>
            {t("ui.ai.cancel")}
          </button>
          {failure !== null && (
            <button
              type="button"
              className="button button--primary button--commit"
              disabled={isStarting}
              onClick={handleRetry}
            >
              <Icon name="refresh" size={14} />
              {t("ui.ai.try_again")}
            </button>
          )}
          {failure === null && isRedirect && (
            <button
              type="button"
              className="button button--primary button--commit"
              disabled={!isPasteReady || isFinishing}
              onClick={() => void handleFinish()}
            >
              <Icon name="check" size={14} />
              {isFinishing ? t("ui.ai.finishing") : t("ui.ai.finish")}
            </button>
          )}
        </>
      }
    >
      {error !== null && (
        <div className="notice notice--error">
          <Icon name="alert" size={15} />
          <div className="notice_body">{error}</div>
        </div>
      )}

      {failure !== null && (
        <div className="notice notice--error">
          <Icon name="alert" size={15} />
          <div className="notice_body">
            {t(failure.key)}
            {failure.message !== "" && (
              <div className="mono faint">{failure.message}</div>
            )}
          </div>
        </div>
      )}

      {login === null ? (
        <div className="ai_login_kinds">
          {kinds.map((kind, index) => (
            <button
              key={kind}
              type="button"
              className="button ai_login_kind"
              autoFocus={index === 0}
              disabled={isStarting}
              onClick={() => void handleStart(kind)}
            >
              {t("ui.ai.continue_with", {
                provider: providerLabel(kind),
              })}
            </button>
          ))}
        </div>
      ) : (
        <>
          <p className="ai_login_hint">
            {isRedirect ? t("ui.ai.redirect_hint") : t("ui.ai.device_hint")}
          </p>

          <div className="ai_login_url_row">
            <a
              className="ai_login_url mono"
              href={login.url}
              target="_blank"
              rel="noreferrer"
            >
              {login.url}
            </a>
            <CopyButton value={login.url} />
          </div>

          {!isRedirect && (
            <div className="ai_login_code_row">
              <span className="ai_login_code mono">{login.user_code}</span>
              <CopyButton value={login.user_code} />
            </div>
          )}

          {isRedirect && (
            <label className="field">
              <span className="field_label">{t("ui.ai.paste_label")}</span>
              <input
                className="input"
                value={pasted}
                autoFocus
                spellCheck={false}
                placeholder={t("ui.ai.paste_placeholder")}
                onChange={(event) => {
                  setPasted(event.target.value);
                }}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && isPasteReady) {
                    void handleFinish();
                  }
                }}
              />
            </label>
          )}

          {failure === null && (
            <div className="ai_login_waiting">
              <StatusDot
                tone="warn"
                label={t("ui.ai.sign_in_waiting")}
                isPulsing
              />
              {secondsLeft !== null && (
                <span className="ai_login_expiry mono">
                  {secondsLeft > 0
                    ? t("ui.ai.expires_in", {
                        left: formatDuration(secondsLeft),
                      })
                    : t("ui.ai.expired")}
                </span>
              )}
            </div>
          )}
        </>
      )}
    </DialogFrame>
  );
}

interface CopyButtonProps {
  value: string;
}

/** Copy one value, confirming in place the way every other copy here does. */
function CopyButton({ value }: CopyButtonProps) {
  const [isCopied, setIsCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await copyText(value);
      setIsCopied(true);
      window.setTimeout(() => {
        setIsCopied(false);
      }, COPIED_CLEAR_MS);
    } catch {
      // The value is on screen; copying by hand still works.
    }
  };

  return (
    <button
      type="button"
      className="button button--small"
      onClick={() => void handleCopy()}
    >
      <Icon name={isCopied ? "check" : "file"} size={13} />
      {isCopied ? t("ui.ai.copied") : t("ui.ai.copy")}
    </button>
  );
}

/** How a flow ended without signing in. */
interface LoginFailure {
  /** The catalog key of the words. */
  key: string;
  /** The gateway's own reason, empty when it sent none. */
  message: string;
}

const EXPIRED_LOGIN: LoginFailure = { key: "code.login_expired", message: "" };

function failedLogin(view: CliproxyApiLoginStateView): LoginFailure {
  return { key: "ui.ai.sign_in_failed", message: view.message.trim() };
}

/** Whether a call failed because the sign-in session ended first. */
function isExpired(cause: unknown): boolean {
  return cause instanceof ApiError && cause.code === "login_expired";
}

/** Drop a sign-in nobody finished; it expires anyway if this never lands. */
async function discardLogin(state: string): Promise<void> {
  try {
    await apiPost("/hub/ai/gateway/account_login/stop", { state });
  } catch {
    // Nothing on screen waits on the cancel being accepted.
  }
}
