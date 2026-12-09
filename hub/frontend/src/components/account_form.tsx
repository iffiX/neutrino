import { useState } from "react";

import { AiToolsBlock } from "./ai_tools_block";
import { ApplyBar } from "./apply_bar";
import { DirectoryPickerModal } from "./directory_picker_modal";
import { Icon } from "./icon";
import { PasswordInput } from "./password_input";
import { Picker } from "./picker";
import { ACCOUNT_APP } from "../ai_tool_rows";
import { apiPost, describeError } from "../api_client";
import { t, useLanguage } from "../i18n";
import { useConfirm } from "../use_confirm";
import { useDraft } from "../use_draft";
import type {
  AccountListView,
  AccountSetRequest,
  AiToolConfigs,
  AvailableAccountView,
} from "../api_types";

import "./account_form.css";

/**
 * The inline form of one available account: the system account, its
 * password on Windows, its share path and its shell each with Browse…, and
 * the AI tools block. Cancel and the apply bar close it.
 *
 * An empty share path or shell sends empty, and the account's own default
 * holds; the field shows that default as its placeholder. The Apply of the
 * first account on a machine with no default account asks first, since it
 * becomes the default.
 */

const WINDOWS_OS = "windows";

/** The shell a Windows account runs when its field is left empty. */
const WINDOWS_SHELL_PLACEHOLDER = "powershell.exe";

/** Which field a path window is open for. */
type BrowseField = "share_path" | "shell_path";

/** What the form edits of an account. */
interface AccountDraft {
  account: string;
  password: string;
  share_path: string;
  shell_path: string;
  tool_configs: AiToolConfigs;
}

interface AccountFormProps {
  deviceId: string;
  /** The machine's accounts, the form's choices and their defaults. */
  view: AccountListView;
  /** The account being edited, or null for a new one. */
  account: AvailableAccountView | null;
  isEditable: boolean;
  onSaved: (view: AccountListView) => void;
  onCancel: () => void;
}

export function AccountForm({
  deviceId,
  view,
  account,
  isEditable,
  onSaved,
  onCancel,
}: AccountFormProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const seed = draftOf(account);
  const { draft, setDraft, isDirty, reset } = useDraft(seed, sameDraft);
  const form = draft ?? seed;
  const name = form.account;
  const [browsing, setBrowsing] = useState<BrowseField | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const confirm = useConfirm();

  const isWindows = view.platform_os === WINDOWS_OS;
  const isNew = account === null;
  const isDefault = isNew
    ? view.default_account === ""
    : account.account === view.default_account;
  const otherApps = [
    ...(account?.modules.includes(ACCOUNT_APP) === true ? [ACCOUNT_APP] : []),
    ...(isDefault ? view.other_apps : []),
  ];
  const taken = view.accounts.map((entry) => entry.account);
  const choices = view.system_accounts.filter(
    (entry) =>
      entry.account === account?.account || !taken.includes(entry.account),
  );
  const details =
    view.system_accounts.find((entry) => entry.account === name) ?? null;
  const shellPlaceholder =
    details?.shell || (isWindows ? WINDOWS_SHELL_PLACEHOLDER : "");
  // A Windows account needs its password the first time.
  const isPasswordMissing =
    isWindows && form.password === "" && account?.has_login !== true;
  const isReady = name !== "" && !isPasswordMissing && isEditable && !isSaving;
  const edit = (fields: Partial<AccountDraft>) => {
    setDraft((held) => ({ ...held, ...fields }));
  };

  const save = async () => {
    setIsSaving(true);
    setError(null);
    const request: AccountSetRequest = {
      device_id: deviceId,
      account: name,
      password: isWindows ? form.password : "",
      share_path: form.share_path.trim(),
      shell_path: form.shell_path.trim(),
      tool_configs: form.tool_configs,
    };
    try {
      onSaved(
        await apiPost<AccountListView>(
          `/agent/module/account/${isNew ? "add" : "set"}`,
          request,
        ),
      );
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsSaving(false);
    }
  };

  const askSave = () => {
    if (!isNew || view.default_account !== "") {
      void save();
      return;
    }
    confirm.ask({
      title: t("ui.accounts.default_title", { account: name }),
      body: t("ui.accounts.default_body", { account: name }),
      confirmLabel: t("ui.accounts.make_default"),
      onConfirm: () => void save(),
    });
  };

  return (
    <div className="inline_form account_form">
      <Picker
        options={choices.map((entry) => ({
          id: entry.account,
          name: entry.account,
          detail: entry.home,
        }))}
        value={name}
        onChange={(picked) => {
          edit({ account: picked });
        }}
        label={t("ui.accounts.system_account")}
        placeholder={t("ui.accounts.system_account_placeholder")}
        isDisabled={!isNew}
      />
      {isWindows && (
        <label className="field">
          <span className="field_label">{t("ui.accounts.password")}</span>
          <PasswordInput
            value={form.password}
            onChange={(password) => {
              edit({ password });
            }}
          />
          <span className="field_hint">{t("ui.accounts.password_hint")}</span>
        </label>
      )}
      <PathField
        label={t("ui.accounts.share_path")}
        value={form.share_path}
        placeholder={details?.home ?? ""}
        isDisabled={name === ""}
        onChange={(path) => {
          edit({ share_path: path });
        }}
        onBrowse={() => {
          setBrowsing("share_path");
        }}
      />
      <PathField
        label={t("ui.accounts.shell")}
        value={form.shell_path}
        placeholder={shellPlaceholder}
        isDisabled={name === ""}
        onChange={(path) => {
          edit({ shell_path: path });
        }}
        onBrowse={() => {
          setBrowsing("shell_path");
        }}
      />
      <div className="field">
        <span className="field_label">{t("ui.accounts.ai_tools")}</span>
        <AiToolsBlock
          configs={form.tool_configs}
          otherApps={otherApps}
          models={view.models}
          isGatewayServing={view.is_gateway_serving}
          isDisabled={!isEditable || isSaving}
          onChange={(configs) => {
            edit({ tool_configs: configs });
          }}
        />
      </div>
      <div className="account_form_foot">
        <button
          type="button"
          className="button button--ghost"
          onClick={onCancel}
        >
          {t("ui.accounts.cancel")}
        </button>
        <ApplyBar
          isDirty={isDirty}
          isBusy={isSaving}
          label={t("ui.accounts.apply", { account: name })}
          hint={t("ui.accounts.apply_hint")}
          isApplyDisabled={!isReady}
          error={error}
          onReset={() => {
            reset();
            setError(null);
          }}
          onApply={askSave}
        />
      </div>
      {browsing !== null && (
        <DirectoryPickerModal
          deviceId={deviceId}
          startPath={
            browsing === "share_path"
              ? form.share_path || (details?.home ?? "")
              : form.shell_path || shellPlaceholder
          }
          pick={browsing === "share_path" ? "directory" : "file"}
          onPick={(path) => {
            edit(
              browsing === "share_path"
                ? { share_path: path }
                : { shell_path: path },
            );
            setBrowsing(null);
          }}
          onCancel={() => {
            setBrowsing(null);
          }}
        />
      )}
      {confirm.modal}
    </div>
  );
}

/** The form's draft of an account, or of a new one. */
function draftOf(account: AvailableAccountView | null): AccountDraft {
  return {
    account: account?.account ?? "",
    password: "",
    share_path: account?.share_path ?? "",
    shell_path: account?.shell_path ?? "",
    tool_configs: account?.tool_configs ?? {},
  };
}

/** The draft as it is. */
function sameDraft(held: AccountDraft): AccountDraft {
  return held;
}

interface PathFieldProps {
  label: string;
  value: string;
  placeholder: string;
  isDisabled: boolean;
  onChange: (value: string) => void;
  onBrowse: () => void;
}

/** A path typed or picked with Browse…, the default as its placeholder. */
function PathField({
  label,
  value,
  placeholder,
  isDisabled,
  onChange,
  onBrowse,
}: PathFieldProps) {
  return (
    <label className="field">
      <span className="field_label">{label}</span>
      <span className="account_form_path">
        <input
          className="input mono"
          value={value}
          placeholder={placeholder}
          spellCheck={false}
          disabled={isDisabled}
          onChange={(event) => {
            onChange(event.target.value);
          }}
        />
        <button
          type="button"
          className="button"
          disabled={isDisabled}
          onClick={onBrowse}
        >
          <Icon name="folder" size={14} />
          {t("ui.accounts.browse")}
        </button>
      </span>
    </label>
  );
}
