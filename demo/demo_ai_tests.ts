import { secondsAgo } from "./demo_fixtures";
import type {
  AiTestFailure,
  AiTestKind,
  AiTestParallel,
  AiTestResult,
  AiTestRun,
  AiTestSetting,
  AiTestSource,
  AiTestView,
  EngineExpertName,
  EngineExpertValue,
} from "../hub/frontend/src/api_types";

/**
 * The gateway's tests in the fake hub: the stored results, and a test that
 * runs for a few seconds. Every number is a sample.
 */

const TICK_MS = 500;
const RESULTS_MAX = 50;
const TOOL_CALLS = 10;
/** How many ticks and how many parts each step takes. */
const STEPS: Record<AiTestRun["step"], { ticks: number; parts: number }> = {
  request: { ticks: 3, parts: 1 },
  speed: { ticks: 9, parts: 3 },
  tool_calls: { ticks: 12, parts: TOOL_CALLS },
  parallel: { ticks: 9, parts: 3 },
};
const TOKEN_ESTIMATES: Record<AiTestKind, number> = {
  speed: 24800,
  tool_calls: 20700,
  parallel: 7900,
};
/** A cloud source's sample numbers. */
const CLOUD_FIRST_TOKEN_S = 1.4;
const CLOUD_WRITE_PER_S = 68;

/** An engine's sample numbers, in tokens per second. */
const ENGINE_RATES: Record<string, { read: number; write: number }> = {
  ollama: { read: 760, write: 38 },
  llama_cpp: { read: 540, write: 33 },
  strata: { read: 1480, write: 74 },
  seppia: { read: 3600, write: 92 },
};

/** What a test needs to know of the source it runs on. */
export interface DemoTestTarget {
  source: AiTestSource;
  /** The settings the engine has; empty for an account or a provider. */
  settings: AiTestSetting[];
  /** Why the source refuses a request; null while it serves. */
  refusal: string | null;
}

interface RunningTest {
  model: string;
  target: DemoTestTarget;
  kinds: AiTestKind[];
  steps: AiTestRun["step"][];
  stepIndex: number;
  ticks: number;
  timer: number;
}

/** The names the sample results show. */
export interface DemoTestNames {
  laptop: string;
  workstation: string;
  aiServer: string;
  desktop: string;
}

export class DemoAiTests {
  private running: RunningTest | null = null;
  private failure: AiTestFailure | null = null;
  private results: AiTestResult[];
  private serial = 0;

  constructor(names: DemoTestNames) {
    this.results = sampleResults(names);
  }

  view(): AiTestView {
    return {
      run: this.runView(),
      failure: this.failure,
      results: this.results,
      token_estimates: TOKEN_ESTIMATES,
    };
  }

  start(model: string, target: DemoTestTarget, kinds: AiTestKind[]): void {
    this.stop();
    this.failure = null;
    this.running = {
      model,
      target,
      kinds,
      steps: ["request", ...kinds],
      stepIndex: 0,
      ticks: 0,
      timer: window.setInterval(() => this.tick(), TICK_MS),
    };
  }

  stop(): void {
    if (this.running !== null) {
      window.clearInterval(this.running.timer);
      this.running = null;
    }
  }

  remove(ids: string[]): void {
    this.results = this.results.filter((result) => !ids.includes(result.id));
  }

  private runView(): AiTestRun | null {
    const test = this.running;
    const step = test?.steps[test.stepIndex];
    if (test === null || step === undefined) {
      return null;
    }
    const { ticks, parts } = STEPS[step];
    const past = test.steps
      .slice(0, test.stepIndex)
      .reduce((sum, entry) => sum + STEPS[entry].ticks, 0);
    const whole = test.steps.reduce(
      (sum, entry) => sum + STEPS[entry].ticks,
      0,
    );
    return {
      model: test.model,
      source: test.target.source,
      kinds: test.kinds,
      step,
      done: Math.floor((parts * test.ticks) / ticks),
      total: parts,
      share: (past + test.ticks) / whole,
      used_tokens: test.steps
        .slice(0, test.stepIndex + 1)
        .reduce(
          (sum, entry) =>
            sum +
            (entry === "request"
              ? 0
              : TOKEN_ESTIMATES[entry] *
                (entry === step ? test.ticks / ticks : 1)),
          0,
        ),
    };
  }

  private tick(): void {
    const test = this.running;
    const step = test?.steps[test.stepIndex];
    if (test === null || step === undefined) {
      return;
    }
    test.ticks += 1;
    if (test.ticks < STEPS[step].ticks) {
      return;
    }
    if (step === "request" && test.target.refusal !== null) {
      this.failure = {
        model: test.model,
        source: test.target.source,
        code: "ai_test_request_failed",
        params: { detail: test.target.refusal },
      };
      this.stop();
      return;
    }
    test.ticks = 0;
    test.stepIndex += 1;
    if (test.stepIndex >= test.steps.length) {
      this.stop();
      this.serial += 1;
      this.results = [
        readingOf(`result_new_${this.serial}`, secondsAgo(0), test),
        ...this.results,
      ].slice(0, RESULTS_MAX);
    }
  }
}

/** A finished test's sample numbers, from the settings its engine had. */
function readingOf(
  id: string,
  endedAt: string,
  test: Pick<RunningTest, "model" | "target" | "kinds">,
): AiTestResult {
  const { source, settings } = test.target;
  const spread = 0.97 + 0.06 * Math.random();
  const rates = ENGINE_RATES[source.module];
  const has = (kind: AiTestKind) => test.kinds.includes(kind);
  const guessed = settings.find((entry) => entry.name === "draft")?.value;
  const write =
    (rates?.write ?? CLOUD_WRITE_PER_S) * spread * (guessed === 0 ? 0.68 : 1);
  const read = (rates?.read ?? 0) * spread;
  return {
    id,
    ended_at: endedAt,
    model: test.model,
    source,
    first_token_s: has("speed")
      ? rates === undefined
        ? CLOUD_FIRST_TOKEN_S * spread
        : 1800 / read
      : null,
    read_per_s: has("speed") && rates !== undefined ? read : null,
    write_per_s: has("speed") ? write : null,
    tool_calls: has("tool_calls") ? { right: 9, total: TOOL_CALLS } : null,
    parallel: has("parallel") ? rounds(write, write * 2.35) : [],
    settings,
  };
}

/** The rounds of a parallel test, from the rates of one request and of
 * four at once. */
function rounds(one: number, four: number): AiTestParallel[] {
  return [
    { agents: 1, write_per_s: one },
    { agents: 2, write_per_s: one + (four - one) / 3 },
    { agents: 4, write_per_s: four },
  ];
}

/** An engine's expert settings in a sample result. */
function expert(
  entries: [EngineExpertName, string, EngineExpertValue][],
): AiTestSetting[] {
  return entries.map(([name, parameter, value]) => ({
    name,
    parameter,
    value,
  }));
}

/** Ollama's settings as a test's result stores them. */
export function ollamaTestSettings({
  version,
  keepAlive,
  contextLength,
  answers,
  gpus,
}: {
  version: string;
  keepAlive: string;
  contextLength: number;
  answers: number;
  gpus: string[];
}): AiTestSetting[] {
  return [
    { name: "version", parameter: "", value: version },
    { name: "keep_alive", parameter: "", value: keepAlive },
    { name: "context_length", parameter: "", value: contextLength },
    { name: "answers", parameter: "", value: answers },
    { name: "gpus", parameter: "", value: gpus.join(", ") },
  ];
}

/** The settings of the other engines as a test's result stores them. */
export function engineTestSettings({
  version,
  keepAlive = "30m",
  contextLength,
  agents,
  gpus,
  expert: expertSettings,
  extraParameters = "",
}: {
  version: string;
  keepAlive?: string;
  contextLength: number;
  agents: number;
  gpus: string[];
  expert: AiTestSetting[];
  extraParameters?: string;
}): AiTestSetting[] {
  return [
    { name: "version", parameter: "", value: version },
    { name: "keep_alive", parameter: "", value: keepAlive },
    { name: "context_length", parameter: "", value: contextLength },
    { name: "agents", parameter: "", value: agents },
    { name: "gpus", parameter: "", value: gpus.join(", ") },
    ...expertSettings,
    { name: "extra_parameters", parameter: "", value: extraParameters },
  ];
}

function strataExpert(
  guessed: number,
  read: number,
  precision: string,
): AiTestSetting[] {
  return expert([
    ["memory_reserve", "--vram-reserve-mib", 700],
    ["conversation_memory", "--conversation-cache-mib", 8],
    ["conversation_disk", "--conversation-spill-mib", 0],
    ["conversation_precision", "--kv", precision],
    ["draft", "--spec", guessed],
    ["read_tokens", "--prefill", read],
    ["answers", "--parallel", 2],
    ["cpu_threads", "--pool-workers", 12],
  ]);
}

function seppiaExpert(precision: string, answers: number): AiTestSetting[] {
  return expert([
    ["memory_reserve", "--vram-reserve", 1024],
    ["conversation_memory", "--kv-host-budget", 8],
    ["conversation_disk", "--kv-disk-budget", 0],
    ["conversation_precision", "--quant kv=", precision],
    ["draft", "--draft-tokens", 5],
    ["read_tokens", "--prefill-chunk", 2048],
    ["answers", "--max-batch", answers],
  ]);
}

const LLAMA_CPP_EXPERT = expert([
  ["memory_reserve", "--fit-target", 1024],
  ["conversation_memory", "--cache-ram", 8],
  ["conversation_precision", "-ctk -ctv", "f16"],
  ["draft", "--spec-draft-n-max", 8],
  ["read_tokens", "-ub", 512],
  ["answers", "-np", 2],
  ["cpu_threads", "-t", 6],
]);

/** The stored results: each engine before and after a change of its
 * settings, and a few accounts and providers. */
function sampleResults(names: DemoTestNames): AiTestResult[] {
  const engine = (module: string, device: string, name: string) => ({
    origin: "engine" as const,
    id: `${module}:${device}`,
    name,
    account_label: "",
    module,
  });
  const strata = engine("strata", "dev_workstation", names.workstation);
  const seppia = engine("seppia", "dev_ai_server", names.aiServer);
  const llama = engine("llama_cpp", "dev_laptop", names.laptop);
  const ollama = engine("ollama", "dev_desktop", names.desktop);
  const claude: AiTestSource = {
    origin: "account",
    id: "claude-b46e20d8-studio@example.com.json",
    name: "claude",
    account_label: "studio@example.com",
    module: "",
  };
  const deepseek: AiTestSource = {
    origin: "provider",
    id: "provider_deepseek",
    name: "DeepSeek",
    account_label: "",
    module: "",
  };
  const strataSettings = (
    version: string,
    guessed: number,
    read: number,
    precision: string,
  ): AiTestSetting[] =>
    engineTestSettings({
      version,
      contextLength: 131072,
      agents: 4,
      gpus: ["GeForce RTX 4080", "GeForce RTX 4080"],
      expert: strataExpert(guessed, read, precision),
    });
  const seppiaSettings = (
    agents: number,
    precision: string,
    contextLength: number,
    version = "0.8.7",
  ): AiTestSetting[] =>
    engineTestSettings({
      version,
      contextLength,
      agents,
      gpus: ["GeForce RTX 4090"],
      expert: seppiaExpert(precision, Math.min(agents, 4)),
    });
  const llamaSettings = engineTestSettings({
    version: "b12604",
    contextLength: 32768,
    agents: 1,
    gpus: ["Radeon RX 7700S"],
    expert: LLAMA_CPP_EXPERT,
    extraParameters: "--split-mode none",
  });
  const ollamaSettings = ollamaTestSettings({
    version: "0.40.16",
    keepAlive: "30m",
    contextLength: 65536,
    answers: 1,
    gpus: ["GeForce RTX 4070", "GeForce RTX 3060"],
  });
  const rows: [
    hoursAgo: number,
    model: string,
    source: AiTestSource,
    readings: [
      first: number | null,
      read: number | null,
      write: number | null,
      right: number | null,
      atOnce: number | null,
    ],
    settings: AiTestSetting[],
  ][] = [
    [
      0.6,
      "qwen4-35b-a3b",
      strata,
      [1.2, 1490, 74.6, 9, 171],
      strataSettings("0.1.99", 4, 4096, "fp16"),
    ],
    [
      0.9,
      "qwen4-35b-a3b",
      strata,
      [3.1, 580, 49.8, 9, 118],
      strataSettings("0.1.99", 0, 512, "fp16"),
    ],
    [
      3,
      "qwen3.8-27b",
      seppia,
      [0.5, 3640, 91.2, 10, 236],
      seppiaSettings(4, "int8", 65536),
    ],
    [
      3.4,
      "qwen3.8-27b",
      seppia,
      [0.5, 3590, 93, 10, 142],
      seppiaSettings(2, "bf16", 32768),
    ],
    [5, "claude-fable-5-2", claude, [1.6, null, 71.4, 10, null], []],
    [
      8,
      "qwen3.8-27b",
      strata,
      [1.4, 1260, 41.3, 9, 96.4],
      strataSettings("0.1.99", 4, 4096, "fp16"),
    ],
    [22, "gemma-4-e4b-it", llama, [3.3, 545, 33.1, 8, null], llamaSettings],
    [25, "deepseek-v4-pro", deepseek, [1.1, null, 58.2, 9, null], []],
    [27, "qwen3.8:27b", ollama, [2.4, 752, 37.9, 9, 41.2], ollamaSettings],
    [
      49,
      "qwen4-35b-a3b",
      strata,
      [3.4, 530, 47.1, 9, null],
      strataSettings("0.1.97", 0, 512, "int8"),
    ],
    [73, "deepseek-flash", deepseek, [0.7, null, 112, 8, null], []],
    [
      98,
      "qwen3.8-27b",
      seppia,
      [0.6, 3020, 84.4, null, null],
      seppiaSettings(2, "bf16", 32768, "0.8.6"),
    ],
  ];
  return rows.map(([hours, model, source, readings, settings], place) => {
    const [first, read, write, right, atOnce] = readings;
    return {
      id: `result_${place}`,
      ended_at: secondsAgo(hours * 3600),
      model,
      source,
      first_token_s: first,
      read_per_s: read,
      write_per_s: write,
      tool_calls: right === null ? null : { right, total: TOOL_CALLS },
      parallel: atOnce === null ? [] : rounds(write ?? 0, atOnce),
      settings,
    };
  });
}
