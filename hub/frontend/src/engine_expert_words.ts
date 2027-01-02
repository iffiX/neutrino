import { t } from "./i18n";
import type { EngineExpertName, EngineExpertValue } from "./api_types";

/** What an engine's expert settings are called, and how their values read. */

/** The description of each setting. */
const LABEL_KEYS: Record<EngineExpertName, string> = {
  memory_reserve: "ui.engine.expert_memory_reserve",
  conversation_memory: "ui.engine.expert_conversation_memory",
  conversation_disk: "ui.engine.expert_conversation_disk",
  conversation_precision: "ui.engine.expert_conversation_precision",
  draft: "ui.engine.expert_draft",
  read_tokens: "ui.engine.expert_read_tokens",
  answers: "ui.engine.expert_answers",
  cpu_threads: "ui.engine.expert_cpu_threads",
};

/** The unit of each amount of memory or disk space, a step of 1024. */
const UNITS: Partial<Record<EngineExpertName, string>> = {
  memory_reserve: "MB",
  conversation_memory: "GB",
  conversation_disk: "GB",
};

/** The bits of each precision, as the engines spell it: one number, or the
 * keys' and the values'. */
const PRECISION_BITS: Record<string, string> = {
  f16: "16",
  fp16: "16",
  bf16: "16",
  q8_0: "8",
  fp8: "8",
  int8: "8",
  k8v4: "8/4",
  q4_0: "4",
  int4: "4",
};

/** The description of an expert setting. */
export function expertLabel(name: EngineExpertName): string {
  return t(LABEL_KEYS[name]);
}

/** The unit of an expert setting's number; empty for a plain count. */
export function expertUnit(name: EngineExpertName): string {
  return UNITS[name] ?? "";
}

/** A value of an expert setting, without its unit. */
export function expertValueText(value: EngineExpertValue): string {
  if (value === 0) {
    return t("ui.engine.off");
  }
  const bits = PRECISION_BITS[String(value)];
  return bits === undefined ? String(value) : t("ui.engine.bits", { bits });
}
