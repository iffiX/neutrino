import type {
  DeviceGpuInfo,
  EngineDeviceView,
  EngineExpertName,
  EngineExpertSetting,
  EngineExpertValue,
  EngineSettingsUpdate,
  LocalEngineDeviceView,
  OllamaDeviceView,
  OllamaGpuSetting,
} from "./api_types";

/** A local engine's settings, as the form's fields hold them and as a
 * request stores them. */

/** The least and the most context length, in tokens. */
export const CONTEXT_LENGTH_MIN = 4096;
export const CONTEXT_LENGTH_MAX = 262144;

/** The system whose one GPU is Apple's and takes no choice. */
const DARWIN = "darwin";

/** The fields every local engine has: the idle time, the context length's
 * field text and one tick per reported GPU. */
export interface EngineFieldsDraft {
  keep_alive: string;
  context_length: string;
  ticks: boolean[];
}

/** What the form starts from: the stored idle time and context length, and
 * a tick per GPU of the report, every card ticked while no list is stored,
 * otherwise the stored card at the same place and of the same vendor, a
 * card the list does not name unticked. */
export function engineFieldsOf(view: LocalEngineDeviceView): EngineFieldsDraft {
  const stored = view.gpus;
  return {
    keep_alive: view.keep_alive,
    context_length: String(view.context_length),
    ticks: view.resources.gpus.map((gpu, place) => {
      if (stored === null) {
        return true;
      }
      const held = stored[place];
      return held !== undefined && held.vendor === gpu.vendor && held.is_used;
    }),
  };
}

/** The GPUs the form lists; none on macOS. */
export function listedGpus(
  view: LocalEngineDeviceView,
  platformOs: string,
): DeviceGpuInfo[] {
  return platformOs === DARWIN ? [] : view.resources.gpus;
}

/** The context length a field's text names: a whole number of tokens
 * within the bounds, null for any other text. */
export function contextLengthOf(text: string): number | null {
  if (!/^\d+$/.test(text.trim())) {
    return null;
  }
  const value = Number(text.trim());
  return value >= CONTEXT_LENGTH_MIN && value <= CONTEXT_LENGTH_MAX
    ? value
    : null;
}

/** The GPUs as the settings store them: null while every card is ticked,
 * otherwise each card of the report with its tick. */
export function gpuSettings(
  gpus: DeviceGpuInfo[],
  ticks: boolean[],
): OllamaGpuSetting[] | null {
  if (gpus.every((_gpu, place) => ticks[place] ?? true)) {
    return null;
  }
  return gpus.map((gpu, place) => ({
    vendor: gpu.vendor,
    is_used: ticks[place] ?? true,
  }));
}

/** The fields of Ollama. */
export interface OllamaDraft extends EngineFieldsDraft {
  answers: number;
}

/** What Ollama's form starts from. */
export function ollamaDraftOf(view: OllamaDeviceView): OllamaDraft {
  return { ...engineFieldsOf(view), answers: view.answers };
}

/** Each expert setting's field text; null on automatic. */
export type ExpertDraft = Partial<Record<EngineExpertName, string | null>>;

/** The fields of an engine that holds one model at a time. */
export interface EngineDraft extends EngineFieldsDraft {
  agents: number;
  expert: ExpertDraft;
  extra_parameters: string;
}

/** What that engine's form starts from, one GPU ticked for an engine that
 * runs on one alone. */
export function engineDraftOf(view: EngineDeviceView): EngineDraft {
  const fields = engineFieldsOf(view);
  const first = fields.ticks.indexOf(true);
  return {
    ...fields,
    ticks: view.is_one_gpu
      ? fields.ticks.map((_tick, place) => place === first)
      : fields.ticks,
    agents: view.agents,
    expert: Object.fromEntries(
      view.expert.map((setting) => [
        setting.name,
        setting.value === null ? null : String(setting.value),
      ]),
    ),
    extra_parameters: view.extra_parameters,
  };
}

/** The value a field's text names for an expert setting: one of its
 * choices, or a whole number within its bounds; null for any other text. */
export function expertValueOf(
  setting: EngineExpertSetting,
  text: string,
): EngineExpertValue | null {
  if (setting.minimum === null || setting.maximum === null) {
    return setting.choices.find((choice) => String(choice) === text) ?? null;
  }
  if (!/^\d+$/.test(text.trim())) {
    return null;
  }
  const value = Number(text.trim());
  const isOff = setting.has_off && value === 0;
  return isOff || (value >= setting.minimum && value <= setting.maximum)
    ? value
    : null;
}

/** The expert settings with a value of the person's, as a request stores
 * them; null while a field holds no valid one. */
export function expertSettings(
  settings: EngineExpertSetting[],
  draft: ExpertDraft,
): EngineSettingsUpdate["expert"] | null {
  const values: EngineSettingsUpdate["expert"] = {};
  for (const setting of settings) {
    const text = draft[setting.name] ?? null;
    if (text === null) {
      continue;
    }
    const value = expertValueOf(setting, text);
    if (value === null) {
      return null;
    }
    values[setting.name] = value;
  }
  return values;
}
