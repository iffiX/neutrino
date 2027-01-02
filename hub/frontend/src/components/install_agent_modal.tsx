import { useEffect, useRef, useState } from "react";

import { DialogFrame } from "./dialog_frame";
import { Icon } from "./icon";
import { Picker } from "./picker";
import { Spinner } from "./spinner";
import { StatusDot } from "./status_dot";
import { VaultPicker } from "./vault_picker";
import { ApiError, apiPost, describeError } from "../api_client";
import { toDeviceLabel } from "../device_level";
import { t, titleText, useLanguage } from "../i18n";
import { stripAnsi } from "../strip_ansi";
import { useTaskStream } from "../use_task_stream";
import type {
  DeviceAddRequest,
  DeviceAgentInstallRequest,
  DeviceView,
  TaskStarted,
} from "../api_types";

/**
 * The **Add over SSH** dialog: the SSH login the hub installs a machine's
 * agent with, and the install.
 *
 * With no device, the person types the host and one press creates the
 * machine's row and installs. With one, it is the machine page's
 * **Reinstall**, filled from the login the hub last used. The credential is
 * one the vault holds: a key or a login, picked here and stored here where
 * it is not stored yet. The login whose password sudo is given on the
 * device comes from the same vault; nothing echoes a secret into the output
 * below.
 */

// The {code, params} an install is refused with, worded.
const INSTALL_ERROR_KEYS: Record<string, string> = {
  agent_offline: "ui.devices.agent_offline",
  unknown_credential: "code.unknown_credential",
  agent_package_missing: "code.agent_package_missing",
};

const DEFAULT_SSH_PORT = 22;

// The last line of an install's output, `[exit N]`.
const EXIT_LINE = /^\[exit (-?\d+)\]$/;

/** Which of the two the person is signing in with. */
type CredentialKind = "key" | "login";

interface InstallAgentModalProps {
  /** The machine to install on again, or null to add one by its host. */
  device: DeviceView | null;
  onClose: () => void;
  /** Called once the install ends, so the page behind can read the outcome. */
  onFinished?: () => void;
}

export function InstallAgentModal({
  device,
  onClose,
  onFinished,
}: InstallAgentModalProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const ssh = device?.ssh ?? null;
  const [host, setHost] = useState(ssh?.host ?? device?.ipv4_address ?? "");
  const [port, setPort] = useState(String(ssh?.port ?? DEFAULT_SSH_PORT));
  const [username, setUsername] = useState(ssh?.username ?? "");
  const [credentialKind, setCredentialKind] = useState<CredentialKind>(
    ssh?.login_id != null ? "login" : "key",
  );
  const [keyId, setKeyId] = useState<string | null>(ssh?.key_id ?? null);
  const [loginId, setLoginId] = useState<string | null>(ssh?.login_id ?? null);
  const [sudoLoginId, setSudoLoginId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [taskId, setTaskId] = useState<string | null>(null);
  const task = useTaskStream(taskId);
  const logRef = useRef<HTMLPreElement | null>(null);
  const wasRunning = useRef(false);

  useEffect(() => {
    const element = logRef.current;
    if (element !== null) {
      element.scrollTop = element.scrollHeight;
    }
  }, [task.lines]);

  useEffect(() => {
    if (task.isRunning) {
      wasRunning.current = true;
      return;
    }
    if (wasRunning.current) {
      wasRunning.current = false;
      onFinished?.();
    }
  }, [task.isRunning, onFinished]);

  const exitCode = shownExitCode(task.lines, task.exitCode);
  const isPortValid = isValidPort(port);
  const hasCredential =
    credentialKind === "key" ? keyId !== null : loginId !== null;
  // One press adds the machine. A failed install leaves no row, and the press
  // adds it again.
  const isFailed =
    !task.isRunning && task.exitCode !== null && task.exitCode !== 0;
  const isStarted = taskId !== null && !isFailed;
  const isAdded = device === null && isStarted;
  const isReady =
    host.trim().length > 0 &&
    username.trim().length > 0 &&
    isPortValid &&
    hasCredential &&
    !task.isRunning &&
    !isAdded;

  const handleSubmit = async () => {
    setError(null);
    setTaskId(null);
    const fields: DeviceAddRequest = {
      host: host.trim(),
      port: Number(port),
      username: username.trim(),
      key_id: credentialKind === "key" ? keyId : null,
      login_id: credentialKind === "login" ? loginId : null,
      sudo_login_id: sudoLoginId,
    };
    const path =
      device === null ? "/hub/device/add" : "/hub/device/agent/install";
    const request: DeviceAddRequest | DeviceAgentInstallRequest =
      device === null ? fields : { ...fields, device_id: device.id };
    try {
      const started = await apiPost<TaskStarted>(path, request);
      setTaskId(started.task_id);
    } catch (cause: unknown) {
      setError(describeInstallError(cause));
    }
  };

  return (
    <DialogFrame
      title={
        device === null
          ? t("ui.install_agent.add_title")
          : titleText("ui.install_agent.reinstall_title", {
              device: toDeviceLabel(device),
            })
      }
      icon="download"
      onClose={onClose}
      foot={
        <>
          <button type="button" className="button" onClick={onClose}>
            {isStarted ? t("ui.dialog.close") : t("ui.confirm.cancel")}
          </button>
          <button
            type="button"
            className="button button--primary button--commit"
            disabled={!isReady}
            onClick={() => void handleSubmit()}
          >
            {task.isRunning ? (
              <Spinner size={13} />
            ) : (
              <Icon name="download" size={14} />
            )}
            {task.isRunning
              ? t("ui.install_agent.running")
              : device === null
                ? t("ui.install_agent.submit")
                : t("ui.install_agent.submit_reinstall")}
          </button>
        </>
      }
    >
      {error !== null && (
        <div className="notice notice--error">
          <Icon name="alert" size={15} />
          <div className="notice_body">{error}</div>
        </div>
      )}

      <div className="field_grid">
        <label className="field">
          <span className="field_label">{t("ui.install_agent.host")}</span>
          <input
            className="input"
            value={host}
            onChange={(event) => {
              setHost(event.target.value);
            }}
          />
        </label>
        <label className="field">
          <span className="field_label">{t("ui.install_agent.port")}</span>
          <input
            className={`input ${isPortValid ? "" : "input--invalid"}`}
            value={port}
            inputMode="numeric"
            onChange={(event) => {
              setPort(event.target.value);
            }}
          />
          {!isPortValid && (
            <span className="field_error">
              {t("ui.install_agent.port_invalid")}
            </span>
          )}
        </label>
        <label className="field">
          <span className="field_label">{t("ui.install_agent.username")}</span>
          <input
            className="input"
            value={username}
            onChange={(event) => {
              setUsername(event.target.value);
            }}
          />
        </label>
        <Picker
          options={[
            { id: "key", name: t("ui.install_agent.kind_key") },
            { id: "login", name: t("ui.install_agent.kind_login") },
          ]}
          value={credentialKind}
          onChange={(id) => {
            setCredentialKind(id as CredentialKind);
          }}
          label={t("ui.install_agent.credential")}
          hint={t("ui.install_agent.credential_hint")}
        />
      </div>

      {credentialKind === "key" ? (
        <VaultPicker
          kind="ssh_key"
          value={keyId}
          onChange={setKeyId}
          label={t("ui.install_agent.key")}
          hint={t("ui.install_agent.key_hint")}
        />
      ) : (
        <VaultPicker
          kind="login"
          value={loginId}
          onChange={setLoginId}
          label={t("ui.install_agent.login")}
          hint={t("ui.install_agent.login_hint")}
        />
      )}

      <VaultPicker
        kind="login"
        value={sudoLoginId}
        onChange={setSudoLoginId}
        label={t("ui.install_agent.sudo_password")}
        hint={t("ui.install_agent.sudo_hint")}
      />

      {taskId !== null && (
        <div className="dialog_log">
          <div className="dialog_log_head">
            <span className="section_label">
              {t("ui.install_agent.output")}
            </span>
            <StatusDot
              tone={
                task.isRunning
                  ? "warn"
                  : exitCode === null
                    ? "idle"
                    : exitCode === 0
                      ? "ok"
                      : "error"
              }
              isPulsing={task.isRunning}
              label={
                task.isRunning
                  ? t("ui.install_agent.running_label")
                  : exitCode === null
                    ? t("ui.task.stream_closed")
                    : t("ui.install_agent.done_label", { code: exitCode })
              }
            />
          </div>
          <pre className="dialog_log_output" ref={logRef}>
            {stripAnsi(task.lines.join("\n"))}
          </pre>
          {task.error !== null && (
            <span className="field_error">{task.error}</span>
          )}
        </div>
      )}
    </DialogFrame>
  );
}

/** Wording for a refused install, from the code the API returned. */
function describeInstallError(cause: unknown): string {
  if (cause instanceof ApiError) {
    if (cause.code === "unsupported_remote_install") {
      const detail = cause.detail as Record<string, unknown> | null;
      const os = String(detail?.os ?? "");
      return os.length === 0
        ? t("ui.install_agent.unsupported_remote_install_unknown")
        : t("code.unsupported_remote_install", { os });
    }
    const key = INSTALL_ERROR_KEYS[cause.code];
    if (key !== undefined) {
      return t(key);
    }
  }
  return describeError(cause);
}

/**
 * The exit status a finished install shows: the N of the `[exit N]` line its
 * output ends with, when the task ended with that same status; null when the
 * output ends with no such line or the task ended with no status.
 */
function shownExitCode(
  lines: readonly string[],
  exitCode: number | null,
): number | null {
  const last = lines.filter((line) => line.trim() !== "").at(-1) ?? "";
  const match = EXIT_LINE.exec(last.trim());
  if (match === null || Number(match[1]) !== exitCode) {
    return null;
  }
  return exitCode;
}

function isValidPort(value: string): boolean {
  if (!/^\d{1,5}$/.test(value)) {
    return false;
  }
  const port = Number(value);
  return port >= 1 && port <= 65535;
}
