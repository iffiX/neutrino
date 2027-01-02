import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { createPortal } from "react-dom";

import "./dialog_layer.css";

/**
 * The window-wide layer every dialog of the panel sits in.
 *
 * A child of the body at the top z-index, so it covers and blurs the sidebar,
 * the top bar and the page, and nothing under it takes a press or the
 * keyboard. A dialog opened from a dialog mounts later and lies above its
 * parent. Escape and a press on the backdrop go to the top dialog alone. An
 * open picker takes Escape before any dialog does (`picker.tsx`). An opened
 * dialog takes the focus, Tab stays inside it, and the focus returns to the
 * control that opened it.
 */

/** The fields a dialog's first focus goes to. */
const FIELDS = [
  'input:not([type="file"])',
  "textarea",
  ".select",
  '[role="switch"]',
]
  .map((field) => `${field}:not(:disabled)`)
  .join(", ");
/** The dialog's way out, the first button of its foot. */
const WAY_OUT = ".dialog_foot button:not(:disabled)";
const TAB_STOPS = "a[href], button, input, textarea, [tabindex]";

/** A mounted dialog: its layer, and what dismisses it. */
interface MountedLayer {
  element: HTMLDivElement | null;
  dismiss: (() => void) | null;
  /** The controls the focus returns to, the nearest first. */
  openers: HTMLElement[];
}

/** Every mounted dialog in the order mounted, the top one last. */
const layers: MountedLayer[] = [];

if (typeof document !== "undefined") {
  document.addEventListener("keydown", takeEscape, true);
  // After the page's own handlers, so a terminal keeps its Tab.
  document.addEventListener("keydown", keepTab);
}

function takeEscape(event: KeyboardEvent): void {
  const dismiss = layers.at(-1)?.dismiss;
  if (event.key !== "Escape" || dismiss === undefined || dismiss === null) {
    return;
  }
  event.preventDefault();
  event.stopPropagation();
  dismiss();
}

/** Turns Tab round at the top dialog's two ends. */
function keepTab(event: KeyboardEvent): void {
  const element = layers.at(-1)?.element;
  if (event.key !== "Tab" || event.defaultPrevented || !element) {
    return;
  }
  const stops = [...element.querySelectorAll<HTMLElement>(TAB_STOPS)].filter(
    (stop) =>
      stop.tabIndex >= 0 &&
      !stop.matches(":disabled") &&
      stop.getClientRects().length > 0,
  );
  const first = stops[0];
  const last = stops.at(-1);
  const active = document.activeElement;
  const isInside = active !== element && element.contains(active);
  if (isInside && active !== (event.shiftKey ? first : last)) {
    return;
  }
  event.preventDefault();
  (event.shiftKey ? last : first)?.focus();
}

/** The focused control, then the openers of the dialog that holds it. A
 * dialog that replaces another returns the focus to the page. */
function focusedOpeners(): HTMLElement[] {
  const active = document.activeElement;
  if (!(active instanceof HTMLElement) || active === document.body) {
    return [];
  }
  const holder = layers.find((layer) => layer.element?.contains(active));
  return [active, ...(holder?.openers ?? [])];
}

/** Focuses a dialog's first field, else its way out, else the dialog. */
function focusInside(element: HTMLElement): void {
  if (element.contains(document.activeElement)) {
    return;
  }
  const target =
    element.querySelector<HTMLElement>(FIELDS) ??
    element.querySelector<HTMLElement>(WAY_OUT) ??
    element;
  target.focus();
}

/** Marks the page and every dialog under the top one inert. */
function settleInert(): void {
  document.getElementById("root")?.toggleAttribute("inert", layers.length > 0);
  layers.forEach((layer, index) => {
    layer.element?.toggleAttribute("inert", index < layers.length - 1);
  });
}

interface DialogLayerProps {
  /** The dialog's name for a screen reader. */
  label?: string;
  /** What Escape and a press on the backdrop do. Null leaves Escape to what
   * the dialog holds, and a press on the backdrop does nothing. */
  onDismiss: (() => void) | null;
  children: ReactNode;
}

export function DialogLayer({ label, onDismiss, children }: DialogLayerProps) {
  const elementRef = useRef<HTMLDivElement | null>(null);
  const [openers] = useState(focusedOpeners);
  const layerRef = useRef<MountedLayer>({
    element: null,
    dismiss: onDismiss,
    openers,
  });
  layerRef.current.dismiss = onDismiss;

  useEffect(() => {
    const layer = layerRef.current;
    layer.element = elementRef.current;
    layers.push(layer);
    settleInert();
    if (layer.element !== null) {
      focusInside(layer.element);
    }
    return () => {
      layers.splice(layers.indexOf(layer), 1);
      settleInert();
      layer.openers
        .find((opener) => opener.isConnected)
        ?.focus({ preventScroll: true });
    };
  }, []);

  return createPortal(
    <div
      ref={elementRef}
      className="dialog_layer"
      role="dialog"
      aria-modal="true"
      aria-label={label}
      tabIndex={-1}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          onDismiss?.();
        }
      }}
    >
      {children}
    </div>,
    document.body,
  );
}
