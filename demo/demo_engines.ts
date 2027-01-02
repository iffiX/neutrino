import { engineTestSettings } from "./demo_ai_tests";
import { DEMO_ENGINES } from "./demo_engine_specs";
import { DemoOllama, GIB, MIB, sampleModel } from "./demo_ollama";
import { DemoRefusal } from "./demo_proxy";
import type { DemoEngineSpec, DemoExpertSpec } from "./demo_engine_specs";
import type {
  DemoOllamaModel,
  DemoOllamaOptions,
  DemoOllamaRow,
} from "./demo_ollama";
import type {
  AiTestSetting,
  EngineDeviceView,
  EngineExpertSetting,
  EngineExpertValue,
  EngineExpertName,
  EngineModelSuggestion,
  EngineParameter,
  EngineSettingsUpdate,
  OllamaGpuSetting,
} from "../hub/frontend/src/api_types";

/**
 * One machine's llama.cpp, Strata or Seppia in the fake hub: what the fake
 * Ollama does, with one model in memory at a time, the settings those
 * engines have beyond it, and a start that fails when the conversations the
 * settings ask for do not fit on the GPUs.
 */

// A model in memory: its file, plus the engine's own part.
const MEMORY_PER_FILE_BYTE = 1.04;
const MEMORY_OVERHEAD_BYTES = 0.4 * GIB;
// The bytes a token of a conversation takes at 16 bits, and the share of
// them each other precision takes.
const TOKEN_BYTES = 16 * 1024;
const PRECISION_SHARES: Record<string, number> = {
  q8_0: 0.5,
  int8: 0.5,
  fp8: 0.5,
  k8v4: 0.375,
  q4_0: 0.25,
  int4: 0.25,
};
// The share of a machine's memory a model may take.
const SYSTEM_MEMORY_SHARE = 0.7;
const TRAINED_CONTEXT = 262144;
const DEFAULT_CONTEXT = 65536;
const ADDRESS =
  /^(hf\.co|huggingface\.co)\/[\w.-]+\/[\w.-]*gguf[\w.-]*(:[\w.-]+)?$/i;

/** The settings a person stores for an engine. */
interface StoredSettings {
  keepAlive: string;
  contextLength: number;
  gpus: OllamaGpuSetting[] | null;
  agents: number;
  expert: Partial<Record<EngineExpertName, EngineExpertValue>>;
  extraParameters: string;
}

interface DemoEngineOptions extends DemoOllamaOptions {
  spec: DemoEngineSpec;
  settings: Partial<StoredSettings>;
}

/** The spec of an engine's module; undefined for any other module. */
export function demoEngineSpec(module: string): DemoEngineSpec | undefined {
  return DEMO_ENGINES.find((spec) => spec.module === module);
}

/** A model's name through the gateway: its own name without the source,
 * the file kind and the quantization. */
export function gatewayName(address: string): string {
  return address
    .slice(address.lastIndexOf("/") + 1)
    .replace(/:.*$/, "")
    .replace(/-GGUF$/i, "")
    .toLowerCase();
}

export class DemoEngine extends DemoOllama {
  private agents = 1;
  private expert: StoredSettings["expert"] = {};
  private extraParameters = "";
  private startError: string | null = null;
  /** The settings the engine last started with. */
  private working: StoredSettings;
  private readonly spec: DemoEngineSpec;

  constructor({ spec, settings, ...options }: DemoEngineOptions) {
    super(options);
    this.spec = spec;
    this.restore({
      ...this.stored(),
      contextLength: DEFAULT_CONTEXT,
      ...settings,
    });
    if (spec.isOneGpu) {
      this.gpus = this.machineGpus.map((gpu, place) => ({
        vendor: gpu.vendor,
        is_used: place === 0,
      }));
    }
    this.working = this.stored();
    for (const model of this.models) {
      model.vramBytes = 0;
    }
    for (const model of this.models.filter((entry) => entry.isLoaded)) {
      model.vramBytes = Math.min(this.modelMemory(model), this.gpuRoom());
    }
  }

  override modelNames(): string[] {
    return this.models.map((model) => gatewayName(model.name));
  }

  override trainedContextOf(name: string): number {
    return (
      this.models.find((model) => gatewayName(model.name) === name)
        ?.trainedContext ?? 0
    );
  }

  engineView(row: DemoOllamaRow): EngineDeviceView {
    return {
      ...this.localEngineView(row),
      agents: this.agents,
      expert: this.spec.expert.map((entry) =>
        this.expertSetting(entry, row.version),
      ),
      extra_parameters: this.extraParameters,
      parameters: this.parametersOf(row.version),
      is_one_gpu: this.spec.isOneGpu,
      start_error: this.startError,
      suggestions: this.suggestions(),
    };
  }

  /** Stores the settings a form sent. */
  set(update: EngineSettingsUpdate): void {
    this.startError = null;
    this.restore({
      keepAlive: update.keep_alive,
      contextLength: update.context_length,
      gpus: update.gpus,
      agents: update.agents,
      expert: update.expert,
      extraParameters: update.extra_parameters,
    });
  }

  /** Ends a restart: the settings hold, or the engine's error stands and
   * the earlier settings are back. */
  finishStart(): void {
    this.startError = this.refusal();
    if (this.startError === null) {
      this.working = this.stored();
    } else {
      this.restore(this.working);
    }
  }

  override pull(name: string): void {
    const trimmed = name.trim().replace(/^https:\/\//, "");
    if (!ADDRESS.test(trimmed)) {
      throw new DemoRefusal("engine_model_name_invalid", { name: trimmed });
    }
    super.pull(trimmed);
  }

  /** Loads a model in the place of the one in memory. */
  override load(name: string): void {
    const model = this.model(name);
    if (!this.isFitting(model.sizeBytes)) {
      throw new DemoRefusal("engine_model_too_large", { name });
    }
    for (const other of this.models) {
      if (other !== model) {
        this.unload(other.name);
      }
    }
    super.load(name);
  }

  /** The settings the engine runs with, as a test's result stores them. */
  override testSettings(version: string): AiTestSetting[] {
    return engineTestSettings({
      version,
      keepAlive: this.keepAlive,
      contextLength: this.contextLength,
      agents: this.agents,
      gpus: this.machineGpus
        .filter((gpu, place) => this.isGpuUsed(gpu, place))
        .map((gpu) => gpu.name),
      expert: this.spec.expert
        .filter((entry) => !this.isMissing(entry, version))
        .map((entry) => ({
          name: entry.name,
          parameter: entry.parameter,
          value: this.valueOf(entry.name),
        })),
      extraParameters: this.extraParameters,
    });
  }

  protected override modelMemory(model: DemoOllamaModel): number {
    return Math.round(this.memoryFor(model.sizeBytes));
  }

  protected override usedGpuSpace(): number {
    const used = this.machineGpus.filter((gpu, place) =>
      this.isGpuUsed(gpu, place),
    ).length;
    const kept = Number(this.valueOf("memory_reserve")) * MIB * used;
    return Math.max(0, super.usedGpuSpace() - kept);
  }

  /** What a model of a file's size takes in memory, in bytes. */
  private memoryFor(sizeBytes: number): number {
    return (
      sizeBytes * MEMORY_PER_FILE_BYTE +
      MEMORY_OVERHEAD_BYTES +
      this.conversationBytes()
    );
  }

  /** What the conversations of every agent take, in bytes. */
  private conversationBytes(): number {
    const precision = String(this.valueOf("conversation_precision"));
    return (
      this.contextLength *
      this.agents *
      TOKEN_BYTES *
      (PRECISION_SHARES[precision] ?? 1)
    );
  }

  /** The engine's own error for the stored settings; null when it starts. */
  private refusal(): string | null {
    const space =
      this.machineGpus.length > 0 ? this.usedGpuSpace() : this.systemSpace();
    const loaded = this.models.find((model) => model.isKept);
    const file =
      this.spec.isOneGpu && loaded !== undefined ? loaded.sizeBytes : 0;
    const free = Math.max(0, space - file);
    const needed = this.conversationBytes();
    return needed <= free
      ? null
      : this.spec.startError(
          (needed / GIB).toFixed(1),
          (free / GIB).toFixed(1),
        );
  }

  private systemSpace(): number {
    return this.memoryTotalMb * MIB * SYSTEM_MEMORY_SHARE;
  }

  private isFitting(sizeBytes: number): boolean {
    const system = this.spec.isOneGpu ? 0 : this.systemSpace();
    return this.memoryFor(sizeBytes) <= this.usedGpuSpace() + system;
  }

  private suggestions(): EngineModelSuggestion[] {
    const held = new Set(this.models.map((model) => model.name));
    return this.spec.suggestions
      .filter((entry) => !held.has(entry.name))
      .map((entry) => ({
        name: entry.name,
        size_bytes: entry.sizeBytes,
        is_fitting: this.isFitting(entry.sizeBytes),
      }));
  }

  /** The value in force for an expert setting. */
  private valueOf(name: EngineExpertName): EngineExpertValue {
    const entry = this.spec.expert.find((spec) => spec.name === name);
    return this.expert[name] ?? entry?.automatic ?? 0;
  }

  /** Whether a version of the engine lacks a setting's parameter. */
  private isMissing(entry: DemoExpertSpec, version: string): boolean {
    const missing = this.spec.missing[version] ?? [];
    return entry.names.every((name) => missing.includes(name));
  }

  private expertSetting(
    entry: DemoExpertSpec,
    version: string,
  ): EngineExpertSetting {
    return {
      name: entry.name,
      parameter: entry.parameter,
      value: this.expert[entry.name] ?? null,
      automatic: entry.automatic,
      choices: entry.choices,
      minimum: entry.bounds?.[0] ?? null,
      maximum: entry.bounds?.[1] ?? null,
      has_off: entry.hasOff ?? false,
      is_available: !this.isMissing(entry, version),
    };
  }

  /** The parameters a version of the engine has. */
  private parametersOf(version: string): EngineParameter[] {
    const missing = this.spec.missing[version] ?? [];
    return [
      ...this.spec.expert.map((entry) => ({
        names: entry.names,
        is_set_elsewhere: true,
      })),
      ...this.spec.parameters,
    ].filter((entry) => !entry.names.every((name) => missing.includes(name)));
  }

  private stored(): StoredSettings {
    return structuredClone({
      keepAlive: this.keepAlive,
      contextLength: this.contextLength,
      gpus: this.gpus,
      agents: this.agents,
      expert: this.expert,
      extraParameters: this.extraParameters,
    });
  }

  private restore(settings: StoredSettings): void {
    const held = structuredClone(settings);
    this.keepAlive = held.keepAlive;
    this.contextLength = held.contextLength;
    this.gpus = held.gpus;
    this.agents = held.agents;
    this.expert = held.expert;
    this.extraParameters = held.extraParameters;
  }
}

/** An engine with no model, as after an install. */
export function newEngine(
  spec: DemoEngineSpec,
  options: Omit<DemoOllamaOptions, "models" | "pulls">,
): DemoEngine {
  return new DemoEngine({
    ...options,
    spec,
    settings: {},
    models: [],
    pulls: [],
  });
}

/** The engine of a sample machine, its first model in memory. */
export function sampleEngine(
  spec: DemoEngineSpec,
  options: Omit<DemoOllamaOptions, "models" | "pulls">,
): DemoEngine {
  const { contextLength, agents, expert, extraParameters, models } =
    spec.sample;
  return new DemoEngine({
    ...options,
    spec,
    settings: { contextLength, agents, expert, extraParameters },
    models: models.map((model, place) =>
      sampleModel(
        model.name,
        model.parameterSize,
        "Q4_K_M",
        model.sizeBytes,
        model.days,
        place === 0,
        TRAINED_CONTEXT,
      ),
    ),
    pulls: [],
  });
}
