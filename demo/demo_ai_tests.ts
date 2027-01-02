import { secondsAgo } from "./demo_fixtures";
import type {
  AiTestEngineSettings,
  AiTestExpertSetting,
  AiTestFailure,
  AiTestKind,
  AiTestResult,
  AiTestRun,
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
  parallel: { ticks: 10, parts: 1 },
};
const TOKEN_ESTIMATES: Record<AiTestKind, number> = {
  speed: 26000,
  tool_calls: 18000,
  parallel: 42000,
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
  /** The settings the engine has; null for an account or a provider. */
  settings: AiTestEngineSettings | null;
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
  const valueOf = (name: EngineExpertName) =>
    settings?.expert.find((entry) => entry.name === name)?.value;
  const guessed = valueOf("draft");
  const write =
    (rates?.write ?? CLOUD_WRITE_PER_S) * spread * (guessed === 0 ? 0.68 : 1);
  const read = (rates?.read ?? 0) * spread;
  const agents = settings?.agents ?? 4;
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
    parallel: has("parallel")
      ? { agents, write_per_s: write * (1 + 0.45 * (agents - 1)) }
      : null,
    has_other_requests: false,
    settings,
  };
}

/** An engine's expert settings in a sample result. */
function expert(
  entries: [EngineExpertName, string, EngineExpertValue][],
): AiTestExpertSetting[] {
  return entries.map(([name, parameter, value]) => ({
    name,
    parameter,
    value,
  }));
}

function strataExpert(
  guessed: number,
  read: number,
  precision: string,
): AiTestExpertSetting[] {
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

function seppiaExpert(
  precision: string,
  answers: number,
): AiTestExpertSetting[] {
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
    module,
  });
  const strata = engine("strata", "dev_workstation", names.workstation);
  const seppia = engine("seppia", "dev_ai_server", names.aiServer);
  const llama = engine("llama_cpp", "dev_laptop", names.laptop);
  const ollama = engine("ollama", "dev_desktop", names.desktop);
  const claude: AiTestSource = {
    origin: "account",
    id: "claude-studio@example.com.json",
    name: "claude",
    module: "",
  };
  const deepseek: AiTestSource = {
    origin: "provider",
    id: "provider_deepseek",
    name: "DeepSeek",
    module: "",
  };
  const strataSettings = (
    version: string,
    guessed: number,
    read: number,
    precision: string,
  ): AiTestEngineSettings => ({
    version,
    keep_alive: "30m",
    context_length: 131072,
    agents: 4,
    gpus: ["GeForce RTX 4080", "GeForce RTX 4080"],
    expert: strataExpert(guessed, read, precision),
    extra_parameters: "",
  });
  const seppiaSettings = (
    agents: number,
    precision: string,
    contextLength: number,
  ): AiTestEngineSettings => ({
    version: "0.8.7",
    keep_alive: "30m",
    context_length: contextLength,
    agents,
    gpus: ["GeForce RTX 4090"],
    expert: seppiaExpert(precision, Math.min(agents, 4)),
    extra_parameters: "",
  });
  const llamaSettings: AiTestEngineSettings = {
    version: "b12604",
    keep_alive: "30m",
    context_length: 32768,
    agents: 1,
    gpus: ["Radeon RX 7700S"],
    expert: LLAMA_CPP_EXPERT,
    extra_parameters: "--split-mode none",
  };
  const ollamaSettings: AiTestEngineSettings = {
    version: "0.40.16",
    keep_alive: "30m",
    context_length: 65536,
    agents: null,
    gpus: ["GeForce RTX 4070", "GeForce RTX 3060"],
    expert: [],
    extra_parameters: "",
  };
  const rows: [
    hoursAgo: number,
    model: string,
    source: AiTestSource,
    readings: [
      first: number | null,
      read: number | null,
      write: number | null,
      right: number | null,
      parallel: [number, number] | null,
    ],
    settings: AiTestEngineSettings | null,
    hasOtherRequests?: boolean,
  ][] = [
    [
      0.6,
      "qwen4-35b-a3b",
      strata,
      [1.2, 1490, 74.6, 9, [4, 171]],
      strataSettings("0.1.99", 4, 4096, "fp16"),
    ],
    [
      0.9,
      "qwen4-35b-a3b",
      strata,
      [3.1, 580, 49.8, 9, [4, 118]],
      strataSettings("0.1.99", 0, 512, "fp16"),
    ],
    [
      3,
      "qwen3.8-27b",
      seppia,
      [0.5, 3640, 91.2, 10, [4, 236]],
      seppiaSettings(4, "int8", 65536),
    ],
    [
      3.4,
      "qwen3.8-27b",
      seppia,
      [0.5, 3590, 93, 10, [2, 142]],
      seppiaSettings(2, "bf16", 32768),
    ],
    [5, "claude-fable-5-2", claude, [1.6, null, 71.4, 10, null], null],
    [
      8,
      "qwen3.8-27b",
      strata,
      [1.4, 1260, 41.3, 9, [4, 96.4]],
      strataSettings("0.1.99", 4, 4096, "fp16"),
      true,
    ],
    [22, "gemma-4-e4b-it", llama, [3.3, 545, 33.1, 8, null], llamaSettings],
    [25, "deepseek-v4-pro", deepseek, [1.1, null, 58.2, 9, null], null],
    [27, "qwen3.8:27b", ollama, [2.4, 752, 37.9, 9, [4, 41.2]], ollamaSettings],
    [
      49,
      "qwen4-35b-a3b",
      strata,
      [3.4, 530, 47.1, 9, null],
      strataSettings("0.1.97", 0, 512, "int8"),
    ],
    [73, "deepseek-flash", deepseek, [0.7, null, 112, 8, null], null],
    [
      98,
      "qwen3.8-27b",
      seppia,
      [0.6, 3020, 84.4, null, null],
      { ...seppiaSettings(2, "bf16", 32768), version: "0.8.6" },
    ],
  ];
  return rows.map(
    ([hours, model, source, readings, settings, hasOtherRequests], place) => {
      const [first, read, write, right, parallel] = readings;
      return {
        id: `result_${place}`,
        ended_at: secondsAgo(hours * 3600),
        model,
        source,
        first_token_s: first,
        read_per_s: read,
        write_per_s: write,
        tool_calls: right === null ? null : { right, total: TOOL_CALLS },
        parallel:
          parallel === null
            ? null
            : { agents: parallel[0], write_per_s: parallel[1] },
        has_other_requests: hasOtherRequests ?? false,
        settings,
      };
    },
  );
}
