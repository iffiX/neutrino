import { ApplyBar } from "./apply_bar";
import { EngineExpert } from "./engine_expert";
import { EngineFields } from "./engine_fields";
import {
  contextLengthOf,
  engineDraftOf,
  expertSettings,
  gpuSettings,
  listedGpus,
} from "../engine_settings_draft";
import { t, useLanguage } from "../i18n";
import { useDraft } from "../use_draft";
import { useEngineApply } from "../use_engine_apply";
import type { EngineDeviceView, EngineSettingsUpdate } from "../api_types";

import "./engine_settings.css";

/**
 * **Settings** of llama.cpp, Strata or Seppia on one machine: the fields of
 * every local engine and how many agents at once, then the **Expert** fold. Applying
 * stores them and restarts the engine, and holds until the machine reports
 * the module where the hub asks it. After settings the engine did not start
 * with, the fields show the earlier ones and the foot the engine's own
 * error.
 */

/** What an agent older than the module reports for it. */
const STATE_UNSUPPORTED = "unsupported";

/** The state of a module whose engine runs, which an apply restarts. */
const STATE_RUNNING = "running";

/** The `want` of a module a person pressed Start on. */
const WANT_RUNNING = "running";

/** How many agents an engine serves at once. */
const AGENT_CHOICES = [1, 2, 4, 8];

interface EngineSettingsProps {
  /** The engine's title. */
  engine: string;
  /** The machine the engine runs on. */
  deviceId: string;
  /** Where the module answers: `/agent/module/<module>`. */
  basePath: string;
  /** The engine's view: the stored settings and the machine's GPUs. */
  saved: EngineDeviceView;
  /** Why nothing here can be applied, or null while it can. */
  blockedHint: string | null;
  /** The machine's system: `linux`, `windows` or `darwin`. */
  platformOs: string;
  /** What the hub asks of the module: `running`, `stopped`, or empty. */
  want: string;
  /** Takes the view the stored settings give. */
  onSaved: (view: EngineDeviceView) => void;
}

export function EngineSettings({
  engine,
  deviceId,
  basePath,
  saved,
  blockedHint,
  platformOs,
  want,
  onSaved,
}: EngineSettingsProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const { draft, setDraft, isDirty, reset } = useDraft(saved, engineDraftOf);
  const apply = useEngineApply(deviceId, basePath, saved, want, onSaved);

  if (draft === null) {
    return null;
  }

  const isUnsupported = saved.state === STATE_UNSUPPORTED;
  const isDisabled = blockedHint !== null || isUnsupported;
  const contextLength = contextLengthOf(draft.context_length);
  const expert = expertSettings(saved.expert, draft.expert);
  const startError = apply.isBusy ? null : saved.start_error;

  const handleApply = async () => {
    if (contextLength === null || expert === null) {
      return;
    }
    const settings: Omit<EngineSettingsUpdate, "device_id"> = {
      keep_alive: draft.keep_alive,
      context_length: contextLength,
      gpus: gpuSettings(saved.resources.gpus, draft.ticks),
      agents: draft.agents,
      expert,
      extra_parameters: draft.extra_parameters.trim(),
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
        isOneGpu={saved.is_one_gpu}
        atOnce={{
          label: t("ui.engine.agents"),
          choices: AGENT_CHOICES,
          value: draft.agents,
          onChange: (agents) => {
            setDraft({ ...draft, agents });
          },
        }}
        isDisabled={isDisabled}
        onChange={(change) => {
          setDraft({ ...draft, ...change });
        }}
      />
      <EngineExpert
        settings={saved.expert}
        draft={draft.expert}
        extraParameters={draft.extra_parameters}
        parameters={saved.parameters}
        isDisabled={isDisabled}
        onChange={(next) => {
          setDraft({ ...draft, expert: next });
        }}
        onExtraParameters={(text) => {
          setDraft({ ...draft, extra_parameters: text });
        }}
      />
      <ApplyBar
        isDirty={isDirty}
        isBusy={apply.isBusy}
        label={t("ui.ollama.settings_apply")}
        hint={
          want !== WANT_RUNNING
            ? t("ui.modules.stopped_hint")
            : t("ui.engine.settings_apply_hint", { engine })
        }
        warning={
          isDirty && saved.state === STATE_RUNNING
            ? t("ui.engine.settings_restart_warning", { engine })
            : undefined
        }
        blockedHint={blockedHint}
        isApplyDisabled={
          isUnsupported || contextLength === null || expert === null
        }
        error={
          apply.error ??
          (startError === null ? null : (
            <>
              <span>{t("ui.engine.start_failed", { engine })}</span>
              <span className="mono engine_settings_error">{startError}</span>
            </>
          ))
        }
        notice={
          apply.isApplied && startError === null ? t("ui.api.applied") : null
        }
        onReset={() => {
          reset();
          apply.clear();
        }}
        onApply={() => void handleApply()}
      />
    </section>
  );
}
