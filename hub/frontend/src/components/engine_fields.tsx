import { useId } from "react";

import { Picker } from "./picker";
import {
  CONTEXT_LENGTH_MAX,
  CONTEXT_LENGTH_MIN,
  contextLengthOf,
} from "../engine_settings_draft";
import { gpuName } from "../gpu_name";
import { t, useLanguage } from "../i18n";
import type { EngineFieldsDraft } from "../engine_settings_draft";
import type { DeviceGpuInfo } from "../api_types";

import "./engine_fields.css";

/**
 * The fields of a local engine's **Settings**: how long a model stays in
 * memory with no request, the most tokens it holds, how many agents or
 * requests it serves at once, and last the machine's GPUs: one checkbox
 * each, or a picker for an engine that runs on one.
 */

/** The idle unload times, `-1` for never. */
const KEEP_ALIVE_CHOICES: { id: string; key: string }[] = [
  { id: "5m", key: "ui.ollama.keep_alive_5m" },
  { id: "30m", key: "ui.ollama.keep_alive_30m" },
  { id: "1h", key: "ui.ollama.keep_alive_1h" },
  { id: "4h", key: "ui.ollama.keep_alive_4h" },
  { id: "-1", key: "ui.ollama.keep_alive_never" },
];

/** The setting of how many agents or requests an engine serves at once. */
interface AtOnceField {
  label: string;
  choices: number[];
  value: number;
  onChange: (count: number) => void;
}

interface EngineFieldsProps {
  draft: EngineFieldsDraft;
  /** The GPUs to list; the row is not drawn for none. */
  gpus: DeviceGpuInfo[];
  /** Whether the engine runs on one GPU alone, which is then picked. */
  isOneGpu?: boolean;
  atOnce: AtOnceField;
  isDisabled: boolean;
  onChange: (change: Partial<EngineFieldsDraft>) => void;
}

export function EngineFields({
  draft,
  gpus,
  isOneGpu = false,
  atOnce,
  isDisabled,
  onChange,
}: EngineFieldsProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const gpusLabelId = useId();
  const contextLengthError =
    contextLengthOf(draft.context_length) === null
      ? t("code.ollama_context_length_invalid", {
          min: CONTEXT_LENGTH_MIN,
          max: CONTEXT_LENGTH_MAX,
        })
      : null;

  return (
    <div className="engine_fields">
      <Picker
        options={KEEP_ALIVE_CHOICES.map((choice) => ({
          id: choice.id,
          name: t(choice.key),
        }))}
        value={draft.keep_alive}
        onChange={(keepAlive) => {
          onChange({ keep_alive: keepAlive });
        }}
        label={t("ui.ollama.keep_alive")}
        isDisabled={isDisabled}
      />
      <label className="field">
        <span className="field_label">{t("ui.ollama.context_length")}</span>
        <input
          className="input"
          type="number"
          inputMode="numeric"
          min={CONTEXT_LENGTH_MIN}
          max={CONTEXT_LENGTH_MAX}
          step={1}
          value={draft.context_length}
          disabled={isDisabled}
          onChange={(event) => {
            onChange({ context_length: event.target.value });
          }}
        />
        {contextLengthError !== null && (
          <span className="field_error">{contextLengthError}</span>
        )}
      </label>
      <Picker
        options={atOnce.choices.map((count) => ({
          id: String(count),
          name: String(count),
        }))}
        value={String(atOnce.value)}
        onChange={(count) => {
          atOnce.onChange(Number(count));
        }}
        label={atOnce.label}
        isDisabled={isDisabled}
      />
      {gpus.length > 0 && isOneGpu && (
        <Picker
          options={gpus.map((gpu, place) => ({
            id: String(place),
            name: gpuName(gpu, place),
          }))}
          value={String(draft.ticks.indexOf(true))}
          onChange={(picked) => {
            onChange({
              ticks: gpus.map((_gpu, place) => String(place) === picked),
            });
          }}
          label={t("ui.engine.gpu")}
          isDisabled={isDisabled}
        />
      )}
      {gpus.length > 0 && !isOneGpu && (
        <div
          className="field engine_fields_gpus"
          role="group"
          aria-labelledby={gpusLabelId}
        >
          <span className="field_label" id={gpusLabelId}>
            {t("ui.ollama.gpus")}
          </span>
          {gpus.map((gpu, place) => (
            <label key={place} className="engine_fields_gpu">
              <input
                type="checkbox"
                checked={draft.ticks[place] ?? true}
                disabled={isDisabled}
                onChange={(event) => {
                  const ticks = [...draft.ticks];
                  ticks[place] = event.target.checked;
                  onChange({ ticks });
                }}
              />
              <span>{gpuName(gpu, place)}</span>
            </label>
          ))}
        </div>
      )}
    </div>
  );
}
