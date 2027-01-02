import { EngineModels } from "./engine_models";
import { EngineSettings } from "./engine_settings";
import { ErrorPanel } from "./error_panel";
import { useLanguage } from "../i18n";
import { useEngineView } from "../use_engine_view";
import type { EngineDeviceView } from "../api_types";

/**
 * The Configure of llama.cpp, Strata or Seppia on one machine:
 * **Settings**, then **Models**, both drawn from one view read every few
 * seconds.
 */

interface EnginePanelsProps {
  /** The engine's title. */
  engine: string;
  /** The machine the engine runs on. */
  deviceId: string;
  /** Where the module answers: `/agent/module/<module>`. */
  basePath: string;
  /** Why nothing here can be applied, or null while it can. */
  blockedHint: string | null;
  /** The machine's system: `linux`, `windows` or `darwin`. */
  platformOs: string;
  /** What the hub asks of the module: `running`, `stopped`, or empty. */
  want: string;
}

/** The placeholder of the pull field: a model's address. */
const ADDRESS_PLACEHOLDER = "hf.co/unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M";

/** The code of a view whose engine did not answer. */
const UNREACHABLE_CODE = "engine_unreachable";

export function EnginePanels({
  engine,
  deviceId,
  basePath,
  blockedHint,
  platformOs,
  want,
}: EnginePanelsProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const resource = useEngineView<EngineDeviceView>(basePath, deviceId);
  const saved = resource.data;

  if (resource.error !== null && saved === null) {
    return <ErrorPanel message={resource.error} onRetry={resource.reload} />;
  }
  if (saved === null) {
    return <div className="skeleton" style={{ height: 160 }} />;
  }

  return (
    <>
      <EngineSettings
        engine={engine}
        deviceId={deviceId}
        basePath={basePath}
        saved={saved}
        blockedHint={blockedHint}
        platformOs={platformOs}
        want={want}
        onSaved={resource.setData}
      />
      <EngineModels
        deviceId={deviceId}
        basePath={basePath}
        saved={saved}
        isEditable={blockedHint === null}
        unreachableCode={UNREACHABLE_CODE}
        placeholder={ADDRESS_PLACEHOLDER}
        suggestions={saved.suggestions}
        onView={resource.setData}
        onRetry={resource.reload}
      />
    </>
  );
}
