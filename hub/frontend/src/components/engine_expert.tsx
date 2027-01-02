import { useId, useState } from "react";

import { EngineExpertRow } from "./engine_expert_row";
import { EngineExtraParameters } from "./engine_extra_parameters";
import { Icon } from "./icon";
import { t, useLanguage } from "../i18n";
import type { ExpertDraft } from "../engine_settings_draft";
import type { EngineExpertSetting, EngineParameter } from "../api_types";

import "./engine_expert.css";

/**
 * **Expert**, the fold of an engine's **Settings**: one row per expert
 * setting the engine has, each on automatic at first, and last the extra
 * start parameters. Its head counts the settings with a value of the
 * person's.
 */

interface EngineExpertProps {
  settings: EngineExpertSetting[];
  /** Each setting's field text; null on automatic. */
  draft: ExpertDraft;
  extraParameters: string;
  /** The start parameters the installed version has. */
  parameters: EngineParameter[];
  isDisabled: boolean;
  onChange: (draft: ExpertDraft) => void;
  onExtraParameters: (text: string) => void;
}

export function EngineExpert({
  settings,
  draft,
  extraParameters,
  parameters,
  isDisabled,
  onChange,
  onExtraParameters,
}: EngineExpertProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const bodyId = useId();
  const [isOpen, setIsOpen] = useState(false);
  const changedCount =
    settings.filter((setting) => (draft[setting.name] ?? null) !== null)
      .length + (extraParameters.trim() === "" ? 0 : 1);

  return (
    <div className="engine_expert">
      <button
        type="button"
        className="button button--ghost button--small engine_expert_toggle"
        aria-expanded={isOpen}
        aria-controls={bodyId}
        onClick={() => {
          setIsOpen(!isOpen);
        }}
      >
        <Icon name={isOpen ? "chevron_down" : "chevron_right"} size={13} />
        {t("ui.engine.expert")}
        {changedCount > 0 && (
          <span className="badge badge--accent">{changedCount}</span>
        )}
      </button>
      {isOpen && (
        <div className="engine_expert_body" id={bodyId}>
          {settings.map((setting) => (
            <EngineExpertRow
              key={setting.name}
              setting={setting}
              text={draft[setting.name] ?? null}
              isDisabled={isDisabled}
              onText={(text) => {
                onChange({ ...draft, [setting.name]: text });
              }}
            />
          ))}
          <EngineExtraParameters
            text={extraParameters}
            parameters={parameters}
            isDisabled={isDisabled}
            onText={onExtraParameters}
          />
        </div>
      )}
    </div>
  );
}
