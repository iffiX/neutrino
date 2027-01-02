import { useId } from "react";

import { filteredParameters } from "../engine_parameters";
import { t, useLanguage } from "../i18n";
import type { EngineParameter } from "../api_types";

/**
 * The last row of **Expert**: the engine's start parameters as a command
 * line holds them, kept as the person wrote them. The ones the engine is
 * not started with stand under the field, the invalid and the repeated on a
 * line each.
 */

interface EngineExtraParametersProps {
  text: string;
  /** The start parameters the installed version has. */
  parameters: EngineParameter[];
  isDisabled: boolean;
  onText: (text: string) => void;
}

export function EngineExtraParameters({
  text,
  parameters,
  isDisabled,
  onText,
}: EngineExtraParametersProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const notesId = useId();
  const { invalid, repeated } = filteredParameters(text, parameters);

  return (
    <label className="engine_expert_row engine_expert_row--extra">
      <span className="engine_expert_label">
        {t("ui.engine.extra_parameters")}
      </span>
      <input
        className="input mono"
        value={text}
        spellCheck={false}
        autoComplete="off"
        aria-describedby={notesId}
        disabled={isDisabled}
        onChange={(event) => {
          onText(event.target.value);
        }}
      />
      <span className="engine_expert_notes field_hint" id={notesId}>
        {invalid.length > 0 && (
          <span>
            {t("ui.engine.parameters_invalid", {
              parameters: unbroken(invalid),
            })}
          </span>
        )}
        {repeated.length > 0 && (
          <span>
            {t("ui.engine.parameters_repeated", {
              parameters: unbroken(repeated),
            })}
          </span>
        )}
      </span>
    </label>
  );
}

/** Parameters on one line, a word joiner after each dash so that none breaks
 * inside. */
function unbroken(parameters: string[]): string {
  return parameters.join(" ").replaceAll("-", "-\u2060");
}
