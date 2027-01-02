import { useState } from "react";

import { DialogFrame } from "./dialog_frame";
import { FileBrowser } from "./file_browser";
import { Icon } from "./icon";
import { t, useLanguage } from "../i18n";

import "./directory_picker_modal.css";

/**
 * A directory on one machine, or in file mode a file, picked by browsing it
 * rather than typed.
 *
 * The file browser in its pick mode, in a modal over a blurred page: it
 * opens at the path already in the field, or at the root, and Choose this
 * folder hands back the directory open. Escape and the backdrop cancel.
 */

interface DirectoryPickerModalProps {
  /** The machine whose directories these are. */
  deviceId: string;
  /** Where the browse starts: the field's path, empty for the root. */
  startPath: string;
  /** What a pick hands back: the directory open, or the file pressed. */
  pick?: "directory" | "file";
  onPick: (path: string) => void;
  onCancel: () => void;
}

export function DirectoryPickerModal({
  deviceId,
  startPath,
  pick = "directory",
  onPick,
  onCancel,
}: DirectoryPickerModalProps) {
  const title = t(
    pick === "file" ? "ui.files.pick_file_title" : "ui.files.pick_title",
  );
  // Redrawn when the panel's language changes.
  useLanguage();
  // The folder open: empty until the first listing, null on the drives.
  const [openPath, setOpenPath] = useState<string | null>("");

  return (
    <DialogFrame
      title={title}
      icon={pick === "file" ? "file" : "folder"}
      className="directory_picker_modal"
      onClose={onCancel}
      foot={
        <>
          <span className="directory_picker_path">
            {openPath ?? (pick === "file" ? "" : t("ui.files.pick_drive"))}
          </span>
          <button type="button" className="button" onClick={onCancel}>
            {t("ui.confirm.cancel")}
          </button>
          {pick === "directory" && (
            <button
              type="button"
              className="button button--primary"
              disabled={openPath === null || openPath === ""}
              onClick={() => {
                onPick(openPath ?? "");
              }}
            >
              <Icon name="check" size={14} />
              {t("ui.files.pick_choose")}
            </button>
          )}
        </>
      }
    >
      <FileBrowser
        deviceId={deviceId}
        startPath={startPath}
        pick={pick}
        onPick={onPick}
        onOpened={setOpenPath}
      />
    </DialogFrame>
  );
}
