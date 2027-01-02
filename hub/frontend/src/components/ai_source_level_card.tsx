import type { ReactNode } from "react";

import { Icon } from "./icon";
import { RowGrip } from "./row_grip";
import { t, useLanguage } from "../i18n";
import type { RowGripHandlers } from "../use_row_drag";

/**
 * A level of the Sources panel: its grip, its number and its rows. While the
 * person picks rows to merge, each row's checkbox takes the grip's place.
 *
 * A level of several sources indents its rows behind a bracket, and the
 * button on the bracket takes it apart. The grip drags the whole level; its
 * rows share the work, so they have no order of their own.
 */

/** The checkbox of each row while the person picks rows to merge. */
export interface AiSourceTicks {
  isTicked: (id: string) => boolean;
  /** Whether the rows of this level cannot be ticked. */
  isDisabled: boolean;
  onTick: (id: string, isTicked: boolean) => void;
}

interface AiSourceLevelCardProps {
  /** The level's place in serving order, from 1. */
  number: number;
  /** The ids of its rows, in order. */
  ids: string[];
  levelRef: (node: HTMLDivElement | null) => void;
  /** Whether the level can be taken apart. */
  isEditable: boolean;
  /** Whether the level itself has another place to go. */
  isReorderable: boolean;
  isDragging: boolean;
  shiftY: number;
  grip: RowGripHandlers;
  /** Null while no merge is being picked. */
  ticks: AiSourceTicks | null;
  nameOf: (id: string) => string;
  renderRow: (id: string) => ReactNode;
  onSplit: () => void;
}

export function AiSourceLevelCard({
  number,
  ids,
  levelRef,
  isEditable,
  isReorderable,
  isDragging,
  shiftY,
  grip,
  ticks,
  nameOf,
  renderRow,
  onSplit,
}: AiSourceLevelCardProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const isMerged = ids.length > 1;
  const wholeLevel = { gridRow: `1 / span ${ids.length}` };

  return (
    <div
      ref={levelRef}
      className={[
        "ai_source_level",
        isMerged ? "ai_source_level--merged" : "",
        isDragging ? "ai_source_level--dragging" : "",
        ticks === null ? "" : "ai_source_level--ticking",
      ].join(" ")}
      style={
        shiftY === 0 ? undefined : { transform: `translateY(${shiftY}px)` }
      }
    >
      {ticks !== null &&
        ids.map((id, index) => (
          <label
            key={id}
            className="ai_source_tick"
            style={{ gridRow: index + 1 }}
          >
            <input
              type="checkbox"
              checked={ticks.isTicked(id)}
              disabled={ticks.isDisabled}
              aria-label={nameOf(id)}
              onChange={(event) => {
                ticks.onTick(id, event.target.checked);
              }}
            />
          </label>
        ))}
      {ticks === null && (
        <span className="ai_source_level_grip" style={wholeLevel}>
          <RowGrip isReorderable={isReorderable} handlers={grip} />
        </span>
      )}
      <span
        className="ai_source_level_number mono"
        style={wholeLevel}
        title={t("ui.ai.source_level", { level: number })}
      >
        {number}
      </span>
      {isMerged && (
        <span className="ai_source_bracket" style={wholeLevel}>
          <button
            type="button"
            className="ai_source_split"
            title={t("ui.ai.level_split")}
            aria-label={t("ui.ai.level_split")}
            disabled={!isEditable}
            onClick={onSplit}
          >
            <Icon name="unlink" size={11} />
          </button>
        </span>
      )}
      {ids.map((id, index) => (
        <div key={id} className="ai_source_slot" style={{ gridRow: index + 1 }}>
          {renderRow(id)}
        </div>
      ))}
    </div>
  );
}
