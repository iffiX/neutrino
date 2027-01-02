import { Picker } from "./picker";
import {
  expertLabel,
  expertUnit,
  expertValueText,
} from "../engine_expert_words";
import { expertValueOf } from "../engine_settings_draft";
import { t, useLanguage } from "../i18n";
import type { PickerOption } from "./picker";
import type { EngineExpertSetting } from "../api_types";

/**
 * One row of **Expert**: a short description, the engine's own parameter in
 * parentheses, and the control. The control's list starts with automatic
 * and the value the hub works out; a number is also typed. A row whose
 * parameter the installed version lacks is greyed and keeps its value.
 */

/** The row that leaves a setting to the hub. */
const AUTOMATIC_ID = "automatic";

/** The text of a setting turned off. */
const OFF_TEXT = "0";

interface EngineExpertRowProps {
  setting: EngineExpertSetting;
  /** The field's text; null on automatic. */
  text: string | null;
  isDisabled: boolean;
  onText: (text: string | null) => void;
}

export function EngineExpertRow({
  setting,
  text,
  isDisabled,
  onText,
}: EngineExpertRowProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const label = expertLabel(setting.name);
  const unit = expertUnit(setting.name);
  const automatic = t("ui.engine.automatic", {
    value: expertValueText(setting.automatic),
  });
  const offWord = t("ui.engine.off");
  const isNumber = setting.minimum !== null;
  const isRefused = text !== null && expertValueOf(setting, text) === null;

  const options: PickerOption[] = [
    { id: AUTOMATIC_ID, name: automatic, isAlwaysShown: true },
  ];
  if (setting.has_off) {
    options.push({ id: offWord, name: offWord, isAlwaysShown: true });
  }
  for (const choice of setting.choices) {
    options.push(
      isNumber
        ? { id: String(choice), name: String(choice) }
        : {
            id: String(choice),
            name: expertValueText(choice),
            detail: String(choice),
          },
    );
  }

  const handleChange = (next: string) => {
    if (next === AUTOMATIC_ID || next === "") {
      onText(null);
    } else {
      onText(next === offWord ? OFF_TEXT : next);
    }
  };

  const shown = setting.has_off && text === OFF_TEXT ? offWord : text;

  return (
    <div
      className={`engine_expert_row ${
        setting.is_available ? "" : "engine_expert_row--unavailable"
      }`}
    >
      <span className="engine_expert_label">
        {label}{" "}
        <span className="mono engine_expert_parameter">
          ({setting.parameter})
        </span>
        {!setting.is_available && (
          <>
            {" "}
            <span className="badge">{t("state.unsupported")}</span>
          </>
        )}
      </span>
      <Picker
        className={text === null ? "engine_expert_automatic" : undefined}
        options={options}
        value={isNumber ? (shown ?? "") : (text ?? AUTOMATIC_ID)}
        onChange={handleChange}
        label={`${label} (${setting.parameter})`}
        placeholder={automatic}
        error={
          isRefused && setting.minimum !== null && setting.maximum !== null
            ? t("code.engine_setting_invalid", {
                min: setting.minimum,
                max: setting.maximum,
              })
            : null
        }
        isTyped={isNumber}
        isLabelHidden
        isInvalid={isRefused}
        isDisabled={isDisabled || !setting.is_available}
      />
      <span className="engine_expert_unit faint">{unit}</span>
    </div>
  );
}
