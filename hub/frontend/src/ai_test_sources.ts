import { providerLabel } from "./ai_provider_labels";
import { moduleTitle } from "./module_title";
import type {
  AiModelResponse,
  AiModelSourceView,
  AiTestSource,
} from "./api_types";

/** Where each served model can be tested, and what a source is called. */

/** Every served name, by name. */
export function testModels(view: AiModelResponse): string[] {
  const names = [...view.cloud, ...view.engine].map((row) => row.model);
  return [...new Set(names)].sort((a, b) => a.localeCompare(b));
}

/** The accounts, the providers and the engines that serve a name. */
export function testSources(
  view: AiModelResponse,
  model: string,
): AiTestSource[] {
  const engine = view.engine.find((row) => row.model === model);
  const stored =
    view.cloud.find((row) => row.model === model)?.sources ?? engine?.sources;
  return [
    ...(stored ?? []).map(storedSource),
    ...(engine?.machines ?? []).map((machine) => ({
      origin: "engine" as const,
      id: `${machine.module}:${machine.device_id}`,
      name: machine.name,
      module: machine.module,
    })),
  ];
}

function storedSource(source: AiModelSourceView): AiTestSource {
  return {
    origin: source.origin,
    id: source.id,
    name: source.name,
    module: "",
  };
}

/** A source's first line: the service, the provider or the engine. */
export function testSourceTitle(source: AiTestSource): string {
  if (source.origin === "engine") {
    return moduleTitle(source.module, source.module);
  }
  return source.origin === "account" ? providerLabel(source.name) : source.name;
}

/** What tells two sources of one title apart: an account's token file
 * without its service and its ending, or an engine's machine. */
export function testSourceDetail(source: AiTestSource): string {
  if (source.origin === "engine") {
    return source.name;
  }
  if (source.origin === "account") {
    return source.id.replace(`${source.name}-`, "").replace(/\.json$/, "");
  }
  return "";
}
