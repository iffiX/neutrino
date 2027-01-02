import type {
  EngineExpertName,
  EngineExpertValue,
  EngineParameter,
} from "../hub/frontend/src/api_types";

/**
 * What sets llama.cpp, Strata and Seppia apart in the fake hub: each expert
 * setting's parameter and values, the parameters each version has, the
 * sample machine's models, the tested models the pull field offers, and how
 * a failed start reads. Every number is a sample.
 */

/** One expert setting of an engine, in the page's order. */
export interface DemoExpertSpec {
  name: EngineExpertName;
  parameter: string;
  /** Every spelling of it the engine's help lists. */
  names: string[];
  automatic: EngineExpertValue;
  choices: EngineExpertValue[];
  /** The bounds of a number; left out for the choices alone. */
  bounds?: [number, number];
  hasOff?: boolean;
}

interface DemoEngineModel {
  name: string;
  parameterSize: string;
  sizeBytes: number;
  /** How many days ago it was pulled. */
  days: number;
}

export interface DemoEngineSpec {
  module: string;
  expert: DemoExpertSpec[];
  /** The parameters no row has: the other settings', the hub's own, and the
   * ones a person may write. */
  parameters: EngineParameter[];
  /** The parameters a version lacks, by version. */
  missing: Record<string, string[]>;
  /** Whether it runs on one GPU alone, which holds the whole model. */
  isOneGpu: boolean;
  suggestions: { name: string; sizeBytes: number }[];
  /** The engine's error when its conversations need more than is free, both
   * in GiB. */
  startError: (needed: string, free: string) => string;
  /** The sample machine's engine; its first model is in memory. */
  sample: {
    /** The installed version; empty for the newest. */
    version: string;
    contextLength: number;
    agents: number;
    expert: Partial<Record<EngineExpertName, EngineExpertValue>>;
    extraParameters: string;
    models: DemoEngineModel[];
  };
}

const QWEN_27B = {
  name: "hf.co/unsloth/Qwen3.8-27B-GGUF:Q4_K_M",
  sizeBytes: 16_540_000_000,
};
const QWEN_35B = {
  name: "hf.co/unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M",
  sizeBytes: 21_170_000_000,
};
const QWEN_122B = {
  name: "hf.co/unsloth/Qwen4-122B-A10B-GGUF:Q4_K_M",
  sizeBytes: 74_300_000_000,
};
const QWEN_397B = {
  name: "hf.co/unsloth/Qwen4-397B-A17B-GGUF:Q4_K_M", // scan: allow
  sizeBytes: 241_000_000_000,
};
const GEMMA_12B = {
  name: "hf.co/unsloth/gemma-4-12B-it-GGUF:Q4_K_M",
  sizeBytes: 7_300_000_000,
};
const GEMMA_E4B = {
  name: "hf.co/unsloth/gemma-4-E4B-it-GGUF:Q4_K_M",
  sizeBytes: 4_970_000_000,
};
const GEMMA_E2B = {
  name: "hf.co/unsloth/gemma-4-E2B-it-GGUF:Q4_K_M",
  sizeBytes: 3_100_000_000,
};
const SUGGESTIONS = [
  QWEN_35B,
  QWEN_27B,
  QWEN_122B,
  QWEN_397B,
  GEMMA_12B,
  GEMMA_E4B,
  GEMMA_E2B,
];

const READ_CHOICES = [512, 1024, 2048, 4096, 8192];
const ANSWER_CHOICES = [1, 2, 4, 8];
const MEMORY_MAX_MB = 16384;
const DISK_MAX_GB = 1024;
const MEMORY_MAX_GB = 256;
const READ_BOUNDS: [number, number] = [64, 8192];
const ANSWER_BOUNDS: [number, number] = [1, 16];
const THREAD_BOUNDS: [number, number] = [1, 64];

/** The parameters a setting of the page or the hub itself sets. */
function setElsewhere(...names: string[][]): EngineParameter[] {
  return names.map((entry) => ({ names: entry, is_set_elsewhere: true }));
}

/** The parameters a person may write. */
function extra(...names: string[][]): EngineParameter[] {
  return names.map((entry) => ({ names: entry, is_set_elsewhere: false }));
}

/** The version of llama.cpp the sample machine has, an older one. */
const OLDER_LLAMA_CPP = "b12604";

export const DEMO_ENGINES: DemoEngineSpec[] = [
  {
    module: "llama_cpp",
    expert: [
      {
        name: "memory_reserve",
        parameter: "--fit-target",
        names: ["--fit-target", "-fitt"],
        automatic: 1024,
        choices: [512, 1024, 2048, 4096],
        bounds: [0, MEMORY_MAX_MB],
      },
      {
        name: "conversation_memory",
        parameter: "--cache-ram",
        names: ["--cache-ram", "-cram"],
        automatic: 8,
        choices: [4, 8, 16],
        bounds: [1, MEMORY_MAX_GB],
        hasOff: true,
      },
      {
        name: "conversation_disk",
        parameter: "--cache-disk",
        names: ["--cache-disk"],
        automatic: 0,
        choices: [16, 32, 64],
        bounds: [1, DISK_MAX_GB],
        hasOff: true,
      },
      {
        name: "conversation_precision",
        parameter: "-ctk -ctv",
        names: ["-ctk", "--cache-type-k", "-ctv", "--cache-type-v"],
        automatic: "f16",
        choices: ["f16", "q8_0", "q4_0"],
      },
      {
        name: "draft",
        parameter: "--spec-draft-n-max",
        names: ["--spec-draft-n-max"],
        automatic: 8,
        choices: [4, 8, 16],
        bounds: [1, 64],
        hasOff: true,
      },
      {
        name: "read_tokens",
        parameter: "-ub",
        names: ["-ub", "--ubatch-size"],
        automatic: 512,
        choices: READ_CHOICES,
        bounds: READ_BOUNDS,
      },
      {
        name: "answers",
        parameter: "-np",
        names: ["-np", "--parallel"],
        automatic: 2,
        choices: ANSWER_CHOICES,
        bounds: ANSWER_BOUNDS,
      },
      {
        name: "cpu_threads",
        parameter: "-t",
        names: ["-t", "--threads"],
        automatic: 6,
        choices: [4, 6, 8],
        bounds: THREAD_BOUNDS,
      },
    ],
    parameters: [
      ...setElsewhere(
        ["-c", "--ctx-size"],
        ["-dev", "--device"],
        ["-m", "--model"],
        ["--host"],
        ["--port"],
        ["--api-key"],
        ["--offline"],
      ),
      ...extra(
        ["-sm", "--split-mode"],
        ["-ts", "--tensor-split"],
        ["--moe-cache-mib"],
      ),
    ],
    missing: { [OLDER_LLAMA_CPP]: ["--cache-disk", "--moe-cache-mib"] },
    isOneGpu: false,
    suggestions: SUGGESTIONS,
    startError: (needed, free) =>
      `error: failed to create context\nerror: conversations need ${needed} GiB, ${free} GiB free`,
    sample: {
      version: OLDER_LLAMA_CPP,
      contextLength: 32768,
      agents: 1,
      expert: { conversation_disk: 32 },
      extraParameters:
        "--split-mode none --moe-cache-mib 2048 --cache-type-k q8_0",
      models: [
        { ...GEMMA_E4B, parameterSize: "8B", days: 4 },
        { ...GEMMA_E2B, parameterSize: "5.1B", days: 11 },
      ],
    },
  },
  {
    module: "strata",
    expert: [
      {
        name: "memory_reserve",
        parameter: "--vram-reserve-mib",
        names: ["--vram-reserve-mib"],
        automatic: 700,
        choices: [700, 1024, 2048, 4096],
        bounds: [0, MEMORY_MAX_MB],
      },
      {
        name: "conversation_memory",
        parameter: "--conversation-cache-mib",
        names: ["--conversation-cache-mib"],
        automatic: 8,
        choices: [8, 16, 32],
        bounds: [1, MEMORY_MAX_GB],
        hasOff: true,
      },
      {
        name: "conversation_disk",
        parameter: "--conversation-spill-mib",
        names: ["--conversation-spill-mib"],
        automatic: 0,
        choices: [16, 32, 64],
        bounds: [1, DISK_MAX_GB],
        hasOff: true,
      },
      {
        name: "conversation_precision",
        parameter: "--kv",
        names: ["--kv"],
        automatic: "fp16",
        choices: ["fp16", "int8", "fp8", "k8v4", "q4_0"],
      },
      {
        name: "draft",
        parameter: "--spec",
        names: ["--spec"],
        automatic: 4,
        choices: [2, 4, 8],
        bounds: [1, 64],
        hasOff: true,
      },
      {
        name: "read_tokens",
        parameter: "--prefill",
        names: ["--prefill"],
        automatic: 4096,
        choices: READ_CHOICES,
        bounds: READ_BOUNDS,
      },
      {
        name: "answers",
        parameter: "--parallel",
        names: ["--parallel"],
        automatic: 2,
        choices: ANSWER_CHOICES,
        bounds: ANSWER_BOUNDS,
      },
      {
        name: "cpu_threads",
        parameter: "--pool-workers",
        names: ["--pool-workers"],
        automatic: 12,
        choices: [8, 12, 16],
        bounds: THREAD_BOUNDS,
      },
    ],
    parameters: [
      ...setElsewhere(
        ["--ctx"],
        ["--gpus"],
        ["--model"],
        ["--host"],
        ["--port"],
        ["--api-key"],
        ["--offline"],
      ),
      ...extra(["--expert-cache"], ["--ram-keep-gib"], ["--lookup-max-t"]),
    ],
    missing: {},
    isOneGpu: false,
    suggestions: SUGGESTIONS,
    startError: (needed, free) =>
      `error: out of GPU memory: conversations need ${needed} GiB, ${free} GiB free`,
    sample: {
      version: "",
      contextLength: 131072,
      agents: 4,
      expert: {},
      extraParameters: "",
      models: [
        { ...QWEN_35B, parameterSize: "35B", days: 6 },
        { ...QWEN_122B, parameterSize: "122B", days: 2 },
        { ...QWEN_27B, parameterSize: "27B", days: 15 },
      ],
    },
  },
  {
    module: "seppia",
    expert: [
      {
        name: "memory_reserve",
        parameter: "--vram-reserve",
        names: ["--vram-reserve"],
        automatic: 1024,
        choices: [512, 1024, 2048, 4096],
        bounds: [0, MEMORY_MAX_MB],
      },
      {
        name: "conversation_memory",
        parameter: "--kv-host-budget",
        names: ["--kv-host-budget"],
        automatic: 8,
        choices: [8, 16, 32],
        bounds: [1, MEMORY_MAX_GB],
        hasOff: true,
      },
      {
        name: "conversation_disk",
        parameter: "--kv-disk-budget",
        names: ["--kv-disk-budget"],
        automatic: 0,
        choices: [16, 32, 64],
        bounds: [1, DISK_MAX_GB],
        hasOff: true,
      },
      {
        name: "conversation_precision",
        parameter: "--quant kv=",
        names: ["--quant"],
        automatic: "bf16",
        choices: ["bf16", "fp8", "int8", "k8v4", "int4"],
      },
      {
        name: "draft",
        parameter: "--draft-tokens",
        names: ["--draft-tokens"],
        automatic: 5,
        choices: [2, 5, 8],
        bounds: [1, 16],
        hasOff: true,
      },
      {
        name: "read_tokens",
        parameter: "--prefill-chunk",
        names: ["--prefill-chunk"],
        automatic: 2048,
        choices: READ_CHOICES,
        bounds: READ_BOUNDS,
      },
      {
        name: "answers",
        parameter: "--max-batch",
        names: ["--max-batch"],
        automatic: 4,
        choices: ANSWER_CHOICES,
        bounds: ANSWER_BOUNDS,
      },
    ],
    parameters: [
      ...setElsewhere(
        ["--max-context"],
        ["--gpu"],
        ["--model"],
        ["--host"],
        ["--port"],
        ["--api-key"],
      ),
      ...extra(["--vram-budget"], ["--peer-gpus"], ["--profile"]),
    ],
    missing: {},
    isOneGpu: true,
    suggestions: SUGGESTIONS,
    startError: (needed, free) =>
      `error: out of GPU memory: conversations need ${needed} GiB, ${free} GiB free`,
    sample: {
      version: "",
      contextLength: 65536,
      agents: 4,
      expert: { conversation_precision: "int8" },
      extraParameters: "",
      models: [
        { ...QWEN_27B, parameterSize: "27B", days: 3 },
        { ...GEMMA_12B, parameterSize: "12B", days: 9 },
      ],
    },
  },
];
