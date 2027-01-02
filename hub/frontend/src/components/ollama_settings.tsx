import { ApplyBar } from "./apply_bar";
import { EngineFields } from "./engine_fields";
import {
  contextLengthOf,
  gpuSettings,
  listedGpus,
  ollamaDraftOf,
} from "../engine_settings_draft";
import { t, useLanguage } from "../i18n";
import { useDraft } from "../use_draft";
import { useEngineApply } from "../use_engine_apply";
import type { OllamaDeviceView, OllamaSettingsUpdate } from "../api_types";

/**
 * **Settings** of the Ollama module on one machine: how long a model a
 * request loaded stays in memory, the most tokens each request holds, how
 * many requests are answered at once, and which of the machine's GPUs the
 * server uses, one checkbox per GPU of its last report. Applying stores them and restarts the server, and holds
 * until the machine reports the module where the hub asks it.
 */

/** What an agent older than the module reports for it. */
const STATE_UNSUPPORTED = "unsupported";

/** The state of a module whose server runs, which an apply restarts. */
const STATE_RUNNING = "running";

/** The `want` of a module a person pressed Start on. */
const WANT_RUNNING = "running";

/** How many requests a loaded model answers at once. */
const ANSWER_CHOICES = [1, 2, 4];

interface OllamaSettingsProps {
  /** The machine Ollama runs on. */
  deviceId: string;
  /** Where the module answers: `/agent/module/ollama`. */
  basePath: string;
  /** The Ollama view: the stored settings and the machine's GPUs. */
  saved: OllamaDeviceView;
  /** Why nothing here can be applied, or null while it can. */
  blockedHint: string | null;
  /** The machine's system: `linux`, `windows` or `darwin`. */
  platformOs: string;
  /** What the hub asks of the module: `running`, `stopped`, or empty. */
  want: string;
  /** Takes the view the stored settings give. */
  onSaved: (view: OllamaDeviceView) => void;
}

export function OllamaSettings({
  deviceId,
  basePath,
  saved,
  blockedHint,
  platformOs,
  want,
  onSaved,
}: OllamaSettingsProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const { draft, setDraft, isDirty, reset } = useDraft(saved, ollamaDraftOf);
  const apply = useEngineApply(deviceId, basePath, saved, want, onSaved);

  if (draft === null) {
    return null;
  }

  const isUnsupported = saved.state === STATE_UNSUPPORTED;
  const contextLength = contextLengthOf(draft.context_length);

  const handleApply = async () => {
    if (contextLength === null) {
      return;
    }
    const settings: Omit<OllamaSettingsUpdate, "device_id"> = {
      keep_alive: draft.keep_alive,
      context_length: contextLength,
      answers: draft.answers,
      gpus: gpuSettings(saved.resources.gpus, draft.ticks),
    };
    await apply.apply(settings);
  };

  return (
    <section
      className={`settings_group ${isDirty ? "settings_group--dirty" : ""}`}
    >
      <div className="settings_group_title">
        <h2>{t("ui.ollama.settings_title")}</h2>
      </div>
      <EngineFields
        draft={draft}
        gpus={listedGpus(saved, platformOs)}
        atOnce={{
          label: t("ui.ollama.answers"),
          choices: ANSWER_CHOICES,
          value: draft.answers,
          onChange: (answers) => {
            setDraft({ ...draft, answers });
          },
        }}
        isDisabled={blockedHint !== null || isUnsupported}
        onChange={(change) => {
          setDraft({ ...draft, ...change });
        }}
      />
      <ApplyBar
        isDirty={isDirty}
        isBusy={apply.isBusy}
        label={t("ui.ollama.settings_apply")}
        hint={
          want !== WANT_RUNNING
            ? t("ui.modules.stopped_hint")
            : t("ui.ollama.settings_apply_hint")
        }
        warning={
          isDirty && saved.state === STATE_RUNNING
            ? t("ui.ollama.settings_restart_warning")
            : undefined
        }
        blockedHint={blockedHint}
        isApplyDisabled={isUnsupported || contextLength === null}
        error={apply.error}
        notice={apply.isApplied ? t("ui.api.applied") : null}
        onReset={() => {
          reset();
          apply.clear();
        }}
        onApply={() => void handleApply()}
      />
    </section>
  );
}
