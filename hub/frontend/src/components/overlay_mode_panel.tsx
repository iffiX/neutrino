import { useEffect, useState } from "react";

import { ApplyBar } from "./apply_bar";
import { Icon } from "./icon";
import { ToggleSwitch } from "./toggle_switch";
import { apiPost, describeError } from "../api_client";
import { t, useLanguage } from "../i18n";
import { interruptionWarning } from "../network_warnings";
import {
  addedKinds,
  kindIcon,
  kindSummary,
  kindTitle,
  unavailableReason,
} from "../overlay_kinds";
import { useDraftSeeding } from "../use_draft_seeding";
import type {
  OverlayChoiceRequest,
  OverlayChoiceView,
  OverlayKindView,
} from "../api_types";

import "./overlay_mode_panel.css";

/**
 * Which ways in this box runs.
 *
 * One card per way in the person added, in the order added. The switch on a
 * card turns it on or off in the draft, and the apply bar makes the draft
 * real; pressing the card itself only picks whose settings show below. A way
 * in this hub cannot run yet keeps its card and says so on it.
 */

interface OverlayModePanelProps {
  choice: OverlayChoiceView;
  selected: string;
  onSelect: (key: string) => void;
  onApplied: (view: OverlayChoiceView) => void;
}

/** Each engine's key and whether it runs, as one comparable string. */
function enabledSignature(enabled: Record<string, boolean>): string {
  return Object.keys(enabled)
    .sort()
    .map((key) => `${key}:${enabled[key] ? 1 : 0}`)
    .join(" ");
}

/** Whether each added way in runs, as applied. */
function storedEnabled(choice: OverlayChoiceView): Record<string, boolean> {
  return Object.fromEntries(
    addedKinds(choice).map((kind) => [kind.key, kind.is_enabled]),
  );
}

export function OverlayModePanel({
  choice,
  selected,
  onSelect,
  onApplied,
}: OverlayModePanelProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const stored = storedEnabled(choice);
  const [held, setEnabled] = useState<Record<string, boolean>>(stored);
  const [isBusy, setIsBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // The draft of the ways in added now: one added since holds its stored
  // switch, and one taken off the list drops out.
  const enabled: Record<string, boolean> = Object.fromEntries(
    Object.entries(stored).map(([key, isOn]) => [key, held[key] ?? isOn]),
  );

  // A switch flipped but not applied stays flipped.
  const storedSignature = enabledSignature(stored);
  const isReseedable = useDraftSeeding(
    enabledSignature(enabled),
    storedSignature,
  );
  useEffect(() => {
    if (!isReseedable(storedSignature)) {
      return;
    }
    setEnabled(storedEnabled(choice));
  }, [choice, storedSignature, isReseedable]);

  const isDirty = enabledSignature(enabled) !== storedSignature;
  const leaving = addedKinds(choice).filter(
    (kind) => kind.is_enabled && enabled[kind.key] === false,
  );

  const apply = async () => {
    if (!isDirty) {
      return;
    }
    setIsBusy(true);
    setError(null);
    const request: OverlayChoiceRequest = {};
    for (const kind of addedKinds(choice)) {
      if (enabled[kind.key] !== kind.is_enabled) {
        request[kind.key as keyof OverlayChoiceRequest] = {
          is_enabled: enabled[kind.key] === true,
        };
      }
    }
    try {
      onApplied(await apiPost<OverlayChoiceView>("/hub/overlay/set", request));
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsBusy(false);
    }
  };

  return (
    <section
      className={`settings_group ${isDirty ? "settings_group--dirty" : ""}`}
    >
      <div className="settings_group_title">
        <h2>{t("ui.overlay.engine_title")}</h2>
      </div>
      <p className="field_hint">{t("ui.overlay.engine_hint")}</p>

      <div className="overlay_choices overlay_choices--ways">
        {addedKinds(choice).map((kind) => (
          <OverlayChoiceCard
            key={kind.key}
            kind={kind}
            isSelected={kind.key === selected}
            isOn={enabled[kind.key] === true}
            isBusy={isBusy}
            onSelect={onSelect}
            onSwitch={(isNowOn) => {
              setError(null);
              setEnabled({ ...enabled, [kind.key]: isNowOn });
              onSelect(kind.key);
            }}
          />
        ))}
      </div>

      <ApplyBar
        isDirty={isDirty}
        isBusy={isBusy}
        label={t("ui.overlay.apply_engine")}
        hint={t("ui.overlay.apply_engine_hint")}
        warning={departureWarning(leaving)}
        error={error}
        onReset={() => {
          setEnabled(storedEnabled(choice));
        }}
        onApply={() => void apply()}
      />
    </section>
  );
}

interface OverlayChoiceCardProps {
  kind: OverlayKindView;
  isSelected: boolean;
  /** Whether the draft has the engine on. */
  isOn: boolean;
  isBusy: boolean;
  onSelect: (key: string) => void;
  onSwitch: (isOn: boolean) => void;
}

/** One way in: pressing it picks its settings, its switch runs it. */
function OverlayChoiceCard({
  kind,
  isSelected,
  isOn,
  isBusy,
  onSelect,
  onSwitch,
}: OverlayChoiceCardProps) {
  const blocked = unavailableReason(kind);
  const summary = kindSummary(kind.key);
  return (
    <div className={`overlay_choice ${isSelected ? "overlay_choice--on" : ""}`}>
      <button
        type="button"
        className="overlay_choice_select"
        aria-pressed={isSelected}
        onClick={() => {
          onSelect(kind.key);
        }}
      >
        <span className="overlay_choice_head">
          <Icon name={kindIcon(kind.key)} size={15} />
          <strong>{kindTitle(kind)}</strong>
          {kind.is_active && <span className="badge">{t("state.active")}</span>}
        </span>
        {summary !== null && (
          <span className="overlay_choice_summary">{summary}</span>
        )}
        {blocked !== null && (
          <span className="overlay_choice_blocked">{blocked}</span>
        )}
      </button>
      <ToggleSwitch
        isOn={isOn}
        label={t("ui.overlay.engine_switch")}
        isDisabled={isBusy || (blocked !== null && !isOn)}
        onChange={onSwitch}
      />
    </div>
  );
}

/**
 * What turning engines off costs: the clients connected through each, and
 * the way into this box from outside where that engine runs now.
 */
function departureWarning(leaving: OverlayKindView[]): string | undefined {
  const lines: string[] = [];
  for (const kind of leaving) {
    if (kind.client_count > 0) {
      lines.push(
        t(
          kind.client_count === 1
            ? "ui.overlay.warning_clients_one"
            : "ui.overlay.warning_clients",
          { count: kind.client_count, title: kindTitle(kind) },
        ),
      );
    }
    if (kind.is_active) {
      lines.push(t("ui.overlay.warning_leaving", { title: kindTitle(kind) }));
    }
  }
  if (lines.length === 0) {
    return undefined;
  }
  return interruptionWarning(...lines);
}
