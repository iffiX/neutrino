import { useRef, useState } from "react";
import type { PointerEvent as ReactPointerEvent } from "react";

/**
 * A list whose rows are dragged by a grip into another order.
 *
 * The dragged row follows the pointer, and every row it has passed over
 * travels one step the other way, which opens the slot it lands in. The list
 * itself changes at the drop alone.
 */

/** One drag in flight, measured from the list as it stood when it started. */
interface RowDragState {
  rowKey: string;
  /** The list's keys at the start; another list ends the drag. */
  keys: string[];
  pointerId: number;
  fromIndex: number;
  toIndex: number;
  startY: number;
  deltaY: number;
  /** How far a passed-over row travels: the dragged row plus the list gap. */
  stepY: number;
  /** Every row's centre before the drag, in viewport coordinates. */
  centersY: number[];
  minDeltaY: number;
  maxDeltaY: number;
}

/** What a row's grip listens to. */
export interface RowGripHandlers {
  onPointerDown: (event: ReactPointerEvent<HTMLSpanElement>) => void;
  onPointerMove: (event: ReactPointerEvent<HTMLSpanElement>) => void;
  onPointerUp: (event: ReactPointerEvent<HTMLSpanElement>) => void;
  onPointerCancel: (event: ReactPointerEvent<HTMLSpanElement>) => void;
}

export interface RowDrag {
  /** Hands the hook a row's element, or null as it goes. */
  register: (rowKey: string, node: HTMLElement | null) => void;
  isDragging: (rowKey: string) => boolean;
  /** How far down a row is drawn from its place, in pixels. */
  shiftOf: (index: number) => number;
  gripOf: (rowKey: string) => RowGripHandlers;
  cancel: () => void;
}

/**
 * @param keys The rows' keys, in the order they are drawn.
 * @param onMove Called at a drop that changed the order.
 */
export function useRowDrag(
  keys: string[],
  onMove: (fromIndex: number, toIndex: number) => void,
): RowDrag {
  const [held, setDrag] = useState<RowDragState | null>(null);
  const nodes = useRef(new Map<string, HTMLElement>());
  const drag =
    held !== null && held.keys.join("\n") === keys.join("\n") ? held : null;

  const handleDown = (
    rowKey: string,
    event: ReactPointerEvent<HTMLSpanElement>,
  ) => {
    const fromIndex = keys.indexOf(rowKey);
    if (fromIndex < 0 || drag !== null) {
      return;
    }
    const rects: DOMRect[] = [];
    for (const key of keys) {
      const node = nodes.current.get(key);
      if (node === undefined) {
        return;
      }
      rects.push(node.getBoundingClientRect());
    }
    const first = rects[0];
    const last = rects[rects.length - 1];
    const dragged = rects[fromIndex];
    if (first === undefined || last === undefined || dragged === undefined) {
      return;
    }
    const second = rects[1];
    const gap = second === undefined ? 0 : second.top - first.bottom;
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    setDrag({
      rowKey,
      keys,
      pointerId: event.pointerId,
      fromIndex,
      toIndex: fromIndex,
      startY: event.clientY,
      deltaY: 0,
      stepY: dragged.height + gap,
      centersY: rects.map((rect) => rect.top + rect.height / 2),
      minDeltaY: first.top - dragged.top,
      maxDeltaY: last.bottom - dragged.bottom,
    });
  };

  const handleMove = (event: ReactPointerEvent<HTMLSpanElement>) => {
    if (drag === null || event.pointerId !== drag.pointerId) {
      return;
    }
    const deltaY = Math.min(
      Math.max(event.clientY - drag.startY, drag.minDeltaY),
      drag.maxDeltaY,
    );
    const centerY = (drag.centersY[drag.fromIndex] ?? 0) + deltaY;
    setDrag({ ...drag, deltaY, toIndex: nearestIndex(drag.centersY, centerY) });
  };

  const handleUp = (event: ReactPointerEvent<HTMLSpanElement>) => {
    if (drag === null || event.pointerId !== drag.pointerId) {
      return;
    }
    if (drag.toIndex !== drag.fromIndex) {
      onMove(drag.fromIndex, drag.toIndex);
    }
    setDrag(null);
  };

  const handleCancel = (event: ReactPointerEvent<HTMLSpanElement>) => {
    if (drag !== null && event.pointerId === drag.pointerId) {
      setDrag(null);
    }
  };

  return {
    register: (rowKey, node) => {
      if (node === null) {
        nodes.current.delete(rowKey);
      } else {
        nodes.current.set(rowKey, node);
      }
    },
    isDragging: (rowKey) => drag?.rowKey === rowKey,
    shiftOf: (index) => rowShiftY(drag, index),
    gripOf: (rowKey) => ({
      onPointerDown: (event) => {
        handleDown(rowKey, event);
      },
      onPointerMove: handleMove,
      onPointerUp: handleUp,
      onPointerCancel: handleCancel,
    }),
    cancel: () => {
      setDrag(null);
    },
  };
}

/** A list with one of its rows moved to another place. */
export function movedRow<Row>(
  list: Row[],
  fromIndex: number,
  toIndex: number,
): Row[] {
  const reordered = [...list];
  const moved = reordered.splice(fromIndex, 1);
  reordered.splice(toIndex, 0, ...moved);
  return reordered;
}

/**
 * The slot the dragged row has reached: the one whose centre it is nearest,
 * so a row trades places once it is more than half way over its neighbour.
 */
function nearestIndex(centersY: number[], centerY: number): number {
  let nearest = 0;
  let shortest = Number.POSITIVE_INFINITY;
  centersY.forEach((slotCenterY, index) => {
    const distance = Math.abs(centerY - slotCenterY);
    if (distance < shortest) {
      shortest = distance;
      nearest = index;
    }
  });
  return nearest;
}

/** Where one row sits while a drag is in flight. */
function rowShiftY(drag: RowDragState | null, index: number): number {
  if (drag === null) {
    return 0;
  }
  if (index === drag.fromIndex) {
    return drag.deltaY;
  }
  if (
    drag.fromIndex < drag.toIndex &&
    index > drag.fromIndex &&
    index <= drag.toIndex
  ) {
    return -drag.stepY;
  }
  if (
    drag.fromIndex > drag.toIndex &&
    index >= drag.toIndex &&
    index < drag.fromIndex
  ) {
    return drag.stepY;
  }
  return 0;
}
