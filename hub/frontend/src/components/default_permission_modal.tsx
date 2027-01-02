import { useState } from "react";

import { ClientPermissionForm } from "./client_permission_form";
import type {
  PermissionDeviceChoice,
  PermissionValue,
} from "./client_permission_form";
import { DialogFrame } from "./dialog_frame";
import { Icon } from "./icon";
import { Spinner } from "./spinner";
import { apiPost, describeError } from "../api_client";
import { defaultPermissionOf } from "../client_permission_value";
import { t, useLanguage } from "../i18n";
import type {
  ClientDefaultPermissionRequest,
  ClientListView,
} from "../api_types";

/**
 * The default permission's dialog: the permission form, with its buttons in
 * the dialog's foot.
 */

const DEFAULT_PERMISSION_PATH = "/hub/client/default_permission/set";

interface DefaultPermissionModalProps {
  /** The list, for the kinds, the rows and the default permission. */
  listView: ClientListView;
  /** The managed devices a filter may name. */
  devices: PermissionDeviceChoice[];
  /** Called with the list the hub returned once the default is saved. */
  onSaved: (view: ClientListView) => void;
  onClose: () => void;
}

export function DefaultPermissionModal({
  listView,
  devices,
  onSaved,
  onClose,
}: DefaultPermissionModalProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const [value, setValue] = useState<PermissionValue | null>(null);
  const [isDirty, setIsDirty] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const save = async () => {
    if (value === null) {
      return;
    }
    setIsSaving(true);
    setError(null);
    const request: ClientDefaultPermissionRequest = value;
    try {
      onSaved(await apiPost<ClientListView>(DEFAULT_PERMISSION_PATH, request));
    } catch (cause: unknown) {
      setError(describeError(cause));
      setIsSaving(false);
    }
  };

  return (
    <DialogFrame
      title={t("ui.clients.default_permission_title")}
      icon="lock"
      isDirty={isDirty}
      onClose={onClose}
      foot={
        <>
          <button
            type="button"
            className="button button--ghost"
            disabled={isSaving}
            onClick={onClose}
          >
            {t("ui.clients.cancel")}
          </button>
          <button
            type="button"
            className="button button--primary button--commit"
            disabled={!isDirty || isSaving}
            onClick={() => void save()}
          >
            {isSaving ? <Spinner size={13} /> : <Icon name="check" size={14} />}
            {t("ui.clients.permission_apply")}
          </button>
        </>
      }
    >
      <p className="field_hint">{t("ui.clients.default_permission_hint")}</p>
      <ClientPermissionForm
        hint={t("ui.clients.default_permission_apply_hint")}
        kinds={listView.permission_kinds}
        rows={listView.permission_rows}
        defaultValue={defaultPermissionOf(listView)}
        applied={defaultPermissionOf(listView)}
        devices={devices}
        canFollowDefault={false}
        onChange={setValue}
        onDirtyChange={setIsDirty}
      />
      {error !== null && (
        <div className="notice notice--error">
          <Icon name="alert" size={15} />
          <div className="notice_body">{error}</div>
        </div>
      )}
    </DialogFrame>
  );
}
