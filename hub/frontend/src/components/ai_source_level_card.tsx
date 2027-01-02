import type { ReactNode } from "react";

import { Icon } from "./icon";
import { RowGrip } from "./row_grip";
import { t, useLanguage } from "../i18n";
import { useRowDrag } from "../use_row_drag";
import type { RowGripHandlers } from "../use_row_drag";

/**
 * A level of the Sources panel: its grip, its number and its rows. While the
 * person picks rows to merge, each row's checkbox takes the grip's place.
 *
 * A level of several sources indents its rows behind a bracket, and the
 * button on the bracket takes it apart. Its own grip drags the level, and
 * each row's grip drags the row inside it.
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
  /** Whether the rows inside it can be dragged, and the level taken apart. */
  isEditable: boolean;
  /** Whether the level itself has another place to go. */
  isReorderable: boolean;
  isDragging: boolean;
  shiftY: number;
  grip: RowGripHandlers;
  /** Null while no merge is being picked. */
  ticks: AiSourceTicks | null;
  nameOf: (id: string) => string;
  renderRow: (id: string, grip: ReactNode) => ReactNode;
  onMoveInside: (fromId: string, toId: string) => void;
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
  onMoveInside,
  onSplit,
}: AiSourceLevelCardProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const drag = useRowDrag(ids, (fromIndex, toIndex) => {
    onMoveInside(ids[fromIndex] ?? "", ids[toIndex] ?? "");
  });
  const isMerged = ids.length > 1;
  const wholeLevel = { gridRow: `1 / span ${ids.length}` };

  return (
    <div
      ref={levelRef}
      className={[
        "ai_source_level",
        isMerged ? "ai_source_level--merged" : "",
        isDragging ? "ai_source_level--dragging" : "",
        drag.isActive ? "ai_source_level--sorting" : "",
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
      {ids.map((id, index) => {
        const rowShiftY = drag.shiftOf(index);
        return (
          <div
            key={id}
            ref={(node) => {
              drag.register(id, node);
            }}
            className={`ai_source_slot ${drag.isDragging(id) ? "ai_source_slot--dragging" : ""}`}
            style={{
              gridRow: index + 1,
              transform:
                rowShiftY === 0 ? undefined : `translateY(${rowShiftY}px)`,
            }}
          >
            {renderRow(
              id,
              isMerged ? (
                <RowGrip
                  isReorderable={isEditable}
                  handlers={drag.gripOf(id)}
                />
              ) : null,
            )}
          </div>
        );
      })}
    </div>
  );
}
