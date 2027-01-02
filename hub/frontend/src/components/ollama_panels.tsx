import { EngineModels } from "./engine_models";
import { ErrorPanel } from "./error_panel";
import { OllamaSettings } from "./ollama_settings";
import { useLanguage } from "../i18n";
import { useEngineView } from "../use_engine_view";
import type { OllamaDeviceView } from "../api_types";

/**
 * The Ollama module's Configure on one machine: **Settings**, then
 * **Models**, both drawn from one view read every few seconds.
 */

interface OllamaPanelsProps {
  /** The machine Ollama runs on. */
  deviceId: string;
  /** Where the module answers: `/agent/module/ollama`. */
  basePath: string;
  /** Why nothing here can be applied, or null while it can. */
  blockedHint: string | null;
  /** The machine's system: `linux`, `windows` or `darwin`. */
  platformOs: string;
  /** What the hub asks of the module: `running`, `stopped`, or empty. */
  want: string;
}

/** The placeholder of the pull field: a model name. */
const NAME_PLACEHOLDER = "qwen3.8:27b";

/** The code of a view whose server did not answer. */
const UNREACHABLE_CODE = "ollama_unreachable";

export function OllamaPanels({
  deviceId,
  basePath,
  blockedHint,
  platformOs,
  want,
}: OllamaPanelsProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const resource = useEngineView<OllamaDeviceView>(basePath, deviceId);
  const saved = resource.data;

  if (resource.error !== null && saved === null) {
    return <ErrorPanel message={resource.error} onRetry={resource.reload} />;
  }
  if (saved === null) {
    return <div className="skeleton" style={{ height: 160 }} />;
  }

  return (
    <>
      <OllamaSettings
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
        placeholder={NAME_PLACEHOLDER}
        onView={resource.setData}
        onRetry={resource.reload}
      />
    </>
  );
}
