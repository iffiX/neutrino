import type { EngineParameter } from "./api_types";

/** An engine's extra start parameters, as a person writes them on one line. */

/** A parameter's first word: one or two dashes and a letter. */
const PARAMETER_PATTERN = /^--?[a-z]/i;
/** The line's words, a quoted value with its spaces among them. */
const WORD_PATTERN = /(?:[^\s"']+|"[^"]*"|'[^']*')+/g;

/** The parameters of a line the engine is not started with, as written. */
export interface FilteredParameters {
  /** The ones the installed version lacks. */
  invalid: string[];
  /** The ones set elsewhere, and each one the line writes again later. */
  repeated: string[];
}

/**
 * Read which parameters of a line the engine is not started with.
 *
 * Args:
 *   line: The parameters as a command line holds them.
 *   parameters: The start parameters the installed version has.
 *
 * Returns:
 *   The filtered parameters, each once. The spellings of one parameter are
 *   one, and of a parameter written twice the last counts.
 */
export function filteredParameters(
  line: string,
  parameters: EngineParameter[],
): FilteredParameters {
  const invalid = new Set<string>();
  const repeated = new Set<string>();
  // The spelling last written of each parameter, by its first spelling.
  const written = new Map<string, string>();
  let hasParameter = false;

  for (const word of line.match(WORD_PATTERN) ?? []) {
    if (!PARAMETER_PATTERN.test(word)) {
      if (!hasParameter) {
        invalid.add(word);
      }
      continue;
    }
    hasParameter = true;
    const name = word.split("=")[0] ?? word;
    const parameter = parameters.find((entry) => entry.names.includes(name));
    if (parameter === undefined) {
      invalid.add(name);
      continue;
    }
    if (parameter.is_set_elsewhere) {
      repeated.add(name);
      continue;
    }
    const key = parameter.names[0] ?? name;
    const earlier = written.get(key);
    if (earlier !== undefined) {
      repeated.add(earlier);
    }
    written.set(key, name);
  }
  return { invalid: [...invalid], repeated: [...repeated] };
}
