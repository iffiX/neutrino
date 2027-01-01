import { t, useLanguage } from "../i18n";
import type { RowGripHandlers } from "../use_row_drag";

import "./row_grip.css";

interface RowGripProps {
  /** Off, the grip is faint and moves nothing. */
  isReorderable: boolean;
  handlers: RowGripHandlers;
}

/** Six dots: the grip a pointer presses to carry a row up or down its list. */
export function RowGrip({ isReorderable, handlers }: RowGripProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  return (
    <span
      className={`row_grip ${isReorderable ? "" : "row_grip--idle"}`}
      title={isReorderable ? t("ui.ai.reorder") : undefined}
      {...(isReorderable ? handlers : {})}
    >
      <svg
        viewBox="0 0 24 24"
        width={14}
        height={14}
        fill="currentColor"
        aria-hidden="true"
        focusable="false"
      >
        <circle cx="9" cy="5" r="1.7" />
        <circle cx="15" cy="5" r="1.7" />
        <circle cx="9" cy="12" r="1.7" />
        <circle cx="15" cy="12" r="1.7" />
        <circle cx="9" cy="19" r="1.7" />
        <circle cx="15" cy="19" r="1.7" />
      </svg>
    </span>
  );
}
