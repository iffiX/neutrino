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
      account_label: "",
      module: machine.module,
    })),
  ];
}

function storedSource(source: AiModelSourceView): AiTestSource {
  return {
    origin: source.origin,
    id: source.id,
    name: source.name,
    account_label: source.account_label,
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

/** What tells two sources of one title apart: the account or an engine's
 * machine; empty for a provider. */
export function testSourceDetail(source: AiTestSource): string {
  return source.origin === "engine" ? source.name : source.account_label;
}
