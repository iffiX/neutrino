import { useState } from "react";

import { DialogLayer } from "./dialog_layer";
import { Icon } from "./icon";
import { formatBytes } from "../format_bytes";
import { t, useLanguage } from "../i18n";
import type { ModuleDataPath } from "../api_types";

import "./confirm_modal.css";
import "./module_uninstall_modal.css";

/**
 * A module's **Uninstall** dialog: the module's data paths in three groups,
 * each with a checkbox, every box checked when the dialog opens. A checked
 * path is deleted with the module and an unchecked one stays. The program
 * and its services always go.
 */

/** The groups of data paths, in the order the dialog lists them, each with
 * its title's key. */
const DATA_PATH_GROUPS: { kind: string; titleKey: string }[] = [
  { kind: "data", titleKey: "ui.modules.uninstall_group_data" },
  {
    kind: "account_data",
    titleKey: "ui.modules.uninstall_group_account_data",
  },
  {
    kind: "service_account",
    titleKey: "ui.modules.uninstall_group_service_account",
  },
];

interface ModuleUninstallModalProps {
  /** What is about to happen: `Uninstall Ollama from My desktop`. */
  title: string;
  /** The module's data paths, as its row reports them. */
  dataPaths: ModuleDataPath[];
  /** Called with the `id` of each checked path. */
  onConfirm: (deleted: string[]) => void;
  onCancel: () => void;
}

export function ModuleUninstallModal({
  title,
  dataPaths,
  onConfirm,
  onCancel,
}: ModuleUninstallModalProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const [checked, setChecked] = useState<string[]>(() =>
    dataPaths.map((entry) => entry.id),
  );

  const toggle = (id: string, isChecked: boolean) => {
    setChecked((current) =>
      isChecked ? [...current, id] : current.filter((held) => held !== id),
    );
  };

  const confirmLabel =
    dataPaths.length === 0
      ? t("ui.modules.uninstall")
      : checked.length === 1
        ? t("ui.modules.uninstall_delete_one")
        : checked.length > 1
          ? t("ui.modules.uninstall_delete", { count: checked.length })
          : t("ui.modules.uninstall_keep");

  return (
    <DialogLayer label={title} onDismiss={onCancel}>
      <div className="confirm_modal module_uninstall">
        <div className="confirm_head">
          <Icon name="alert" size={16} />
          <h2>{title}</h2>
        </div>
        <div className="confirm_body">
          <p>{t("ui.modules.uninstall_always")}</p>
          {dataPaths.length === 0 ? (
            <p>{t("ui.modules.uninstall_no_data")}</p>
          ) : (
            DATA_PATH_GROUPS.map((group) => {
              const entries = dataPaths.filter(
                (entry) => entry.kind === group.kind,
              );
              if (entries.length === 0) {
                return null;
              }
              return (
                <div key={group.kind} className="module_uninstall_group">
                  <span className="section_label">{t(group.titleKey)}</span>
                  {entries.map((entry) => (
                    <label key={entry.id} className="module_uninstall_path">
                      <input
                        type="checkbox"
                        checked={checked.includes(entry.id)}
                        onChange={(event) => {
                          toggle(entry.id, event.target.checked);
                        }}
                      />
                      <span className="module_uninstall_text">
                        <span className="module_uninstall_name mono">
                          {group.kind === "service_account"
                            ? entry.account
                            : entry.path}
                        </span>
                        <span className="module_uninstall_note faint">
                          {pathNote(entry, dataPaths)}
                        </span>
                      </span>
                    </label>
                  ))}
                </div>
              );
            })
          )}
        </div>
        <div className="confirm_foot">
          <button type="button" className="button" onClick={onCancel}>
            {t("ui.confirm.cancel")}
          </button>
          <button
            type="button"
            className="button button--danger"
            onClick={() => {
              onConfirm(
                dataPaths
                  .map((entry) => entry.id)
                  .filter((id) => checked.includes(id)),
              );
            }}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </DialogLayer>
  );
}

/** The faint words beside a path: its size, the account a folder belongs
 * to, or an account's home. A directory listed beside its own parts reads
 * as the rest of its data, before its size. */
function pathNote(entry: ModuleDataPath, dataPaths: ModuleDataPath[]): string {
  if (entry.kind === "service_account") {
    return entry.path;
  }
  if (entry.kind === "account_data") {
    return entry.account;
  }
  const size =
    entry.size_bytes === undefined || entry.size_bytes === null
      ? ""
      : formatBytes(entry.size_bytes);
  if (!hasPartsListed(entry, dataPaths)) {
    return size;
  }
  const rest = t("ui.modules.uninstall_rest");
  return size === "" ? rest : `${rest} · ${size}`;
}

/** Whether another data path of the module lies inside this one. */
function hasPartsListed(
  entry: ModuleDataPath,
  dataPaths: ModuleDataPath[],
): boolean {
  return dataPaths.some(
    (other) =>
      other.kind === "data" &&
      other.id !== entry.id &&
      (other.path.startsWith(`${entry.path}/`) ||
        other.path.startsWith(`${entry.path}\\`)),
  );
}
