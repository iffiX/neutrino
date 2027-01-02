import type { ReactNode } from "react";

import { DialogLayer } from "./dialog_layer";
import { Icon } from "./icon";
import type { IconName } from "./icon";
import { splitTitle, useLanguage } from "../i18n";

import "./dialog_frame.css";

/**
 * The frame every dialog of the panel is drawn in: the install dialog's.
 *
 * A head with the title, a body that scrolls, and a foot with the dialog's
 * buttons at its right, the way out first. Escape and the backdrop close it,
 * closing only this layer.
 */

interface DialogFrameProps {
  /** The title, its names marked by `titleText`. */
  title: string;
  icon: IconName;
  /** Beside the title, at the head's right: the catalog's search box. */
  headAction?: ReactNode;
  /** `dialog--wide` for the catalog, `dialog--narrow` for a confirmation. */
  className?: string;
  /** Whether anything in a dialog with Save differs from what it opened
   * on, which lights its frame. */
  isDirty?: boolean;
  /** The foot's buttons: Cancel, or Close where nothing is submitted, then
   * the action. */
  foot: ReactNode;
  /** What Escape and the backdrop do. Null while they do nothing. */
  onClose: (() => void) | null;
  children: ReactNode;
}

export function DialogFrame({
  title,
  icon,
  headAction,
  className = "",
  isDirty = false,
  foot,
  onClose,
  children,
}: DialogFrameProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const parts = splitTitle(title);

  return (
    <DialogLayer label={parts.join("")} onDismiss={onClose}>
      <div className={`dialog ${className} ${isDirty ? "dialog--dirty" : ""}`}>
        <div className="dialog_head">
          <div className="dialog_title">
            <Icon name={icon} size={15} />
            <h2>
              {parts.map((part, index) =>
                index % 2 === 1 ? (
                  <span key={index} className="dialog_title_name">
                    {part}
                  </span>
                ) : (
                  part
                ),
              )}
            </h2>
          </div>
          {headAction}
        </div>
        <div className="dialog_body">{children}</div>
        <div className="dialog_foot">{foot}</div>
      </div>
    </DialogLayer>
  );
}
