import { useLayoutEffect, useRef, useState } from "react";

import { ModuleIcon } from "./module_icon";
import { Picker } from "./picker";
import { ToggleSwitch } from "./toggle_switch";
import {
  CODING_AGENT_TOOLS,
  EFFORT_KEY,
  REASONING_EFFORTS,
  TOOL_ICONS,
  choicesOf,
  isRowOn,
} from "../ai_tool_rows";
import { t, useLanguage } from "../i18n";
import type { AiToolChoice, AiToolConfigs, AiToolRow } from "../api_types";
import type { PickerOption } from "./picker";

import "./ai_tools_block.css";

/**
 * An account's AI tools under their title: the Coding agent and Other apps
 * tabs, each with the count of its rows on, **All on** and **All off** for
 * the open tab, on the title's line while there is one tab, and one
 * row per tool, its switch, icon and name and, while it is on, its pickers in
 * two aligned columns, Claude Code's with the cache time's switch under them. The list stands eight rows high and scrolls the rest.
 * While the gateway serves no model, a row that is off stays off.
 */

const CODING_TAB = "coding_agent";
const OTHER_TAB = "other_apps";

/** The rows the list shows before it scrolls. */
const VISIBLE_ROWS = 8;

/** The list frame's top and bottom border, in pixels. */
const LIST_BORDERS_PX = 2;

const ICON_PX = 18;

/** The row that holds the cache time's switch. */
const CLAUDE_TOOL = "claude";

/** The picker's row for no entry: the gateway's default. */
const GATEWAY_DEFAULT = "";

/** The label of each choice. */
const CHOICE_KEYS: Record<AiToolChoice, string> = {
  default: "ui.ai_tools.slot_default",
  opus: "ui.ai_tools.slot_opus",
  sonnet: "ui.ai_tools.slot_sonnet",
  haiku: "ui.ai_tools.slot_haiku",
  model: "ui.ai_tools.model",
  model_reasoning_effort: "ui.ai_tools.codex_effort",
};

interface AiToolsBlockProps {
  title: string;
  configs: AiToolConfigs;
  /** The Other apps rows of this account. */
  otherApps: string[];
  /** The names the gateway serves. */
  models: string[];
  isGatewayServing: boolean;
  isDisabled: boolean;
  onChange: (configs: AiToolConfigs) => void;
}

export function AiToolsBlock({
  title,
  configs,
  otherApps,
  models,
  isGatewayServing,
  isDisabled,
  onChange,
}: AiToolsBlockProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const [selected, setSelected] = useState(CODING_TAB);
  const listRef = useRef<HTMLDivElement | null>(null);
  const tabs = [
    { key: CODING_TAB, tools: CODING_AGENT_TOOLS },
    { key: OTHER_TAB, tools: otherApps },
  ].filter((tab) => tab.tools.length > 0);
  const openTab =
    selected === OTHER_TAB && otherApps.length > 0 ? OTHER_TAB : CODING_TAB;
  const tools = openTab === OTHER_TAB ? otherApps : CODING_AGENT_TOOLS;
  const onCount = (list: string[]) =>
    list.filter((tool) => isRowOn(configs, tool)).length;
  const openOnCount = onCount(tools);

  useLayoutEffect(() => {
    const list = listRef.current;
    if (list === null) {
      return;
    }
    const last = list.children[VISIBLE_ROWS - 1];
    list.style.maxHeight =
      list.children.length > VISIBLE_ROWS && last instanceof HTMLElement
        ? `${last.offsetTop + last.offsetHeight + LIST_BORDERS_PX}px`
        : "";
  });

  const modelOptions: PickerOption[] = [
    { id: GATEWAY_DEFAULT, name: t("ui.ai_tools.gateway_default") },
    ...models.map((model) => ({ id: model, name: model })),
  ];
  const effortOptions: PickerOption[] = [
    { id: GATEWAY_DEFAULT, name: t("ui.ai_tools.gateway_default") },
    ...REASONING_EFFORTS.map((level) => ({ id: level, name: level })),
  ];
  const rowOf = (tool: string): AiToolRow =>
    configs[tool] ?? { is_enabled: false };
  const valueOf = (row: AiToolRow, choice: AiToolChoice) => {
    const value = row[choice] ?? GATEWAY_DEFAULT;
    const known = choice === EFFORT_KEY ? REASONING_EFFORTS : models;
    return known.includes(value) ? value : GATEWAY_DEFAULT;
  };
  const setRow = (tool: string, row: AiToolRow) => {
    onChange({ ...configs, [tool]: row });
  };
  const pick = (tool: string, choice: AiToolChoice, value: string) => {
    const row = { ...rowOf(tool) };
    if (value === GATEWAY_DEFAULT) {
      delete row[choice];
    } else {
      row[choice] = value;
    }
    setRow(tool, row);
  };
  const setCacheTime = (held: AiToolRow, isAutomatic: boolean) => {
    const row = { ...held };
    if (isAutomatic) {
      delete row.is_cache_time_automatic;
    } else {
      row.is_cache_time_automatic = false;
    }
    setRow(CLAUDE_TOOL, row);
  };
  const setAll = (isOn: boolean) => {
    const next = { ...configs };
    for (const tool of tools) {
      next[tool] = { ...rowOf(tool), is_enabled: isOn };
    }
    onChange(next);
  };

  const bulk = (
    <span className="ai_tools_bulk">
      <button
        type="button"
        className="button button--ghost button--small"
        disabled={
          isDisabled || !isGatewayServing || openOnCount === tools.length
        }
        onClick={() => {
          setAll(true);
        }}
      >
        {t("ui.ai_tools.all_on")}
      </button>
      <button
        type="button"
        className="button button--ghost button--small"
        disabled={isDisabled || openOnCount === 0}
        onClick={() => {
          setAll(false);
        }}
      >
        {t("ui.ai_tools.all_off")}
      </button>
    </span>
  );

  return (
    <div className="ai_tools_block">
      <div className="ai_tools_head">
        <h3>{title}</h3>
        {tabs.length === 1 && bulk}
      </div>
      {tabs.length > 1 && (
        <div className="ai_tools_bar">
          <div className="ai_tools_tabs" role="tablist" aria-label={title}>
            {tabs.map((tab) => (
              <button
                key={tab.key}
                type="button"
                role="tab"
                aria-selected={tab.key === openTab}
                className={`ai_tools_tab ${
                  tab.key === openTab ? "ai_tools_tab--on" : ""
                }`}
                onClick={() => {
                  setSelected(tab.key);
                }}
              >
                {t(`ui.ai_tools.${tab.key}`)}
                <span className="ai_tools_count mono">
                  {onCount(tab.tools)}/{tab.tools.length}
                </span>
              </button>
            ))}
          </div>
          {bulk}
        </div>
      )}
      <div className="ai_tools_list" ref={listRef}>
        {tools.map((tool) => {
          const row = rowOf(tool);
          const name = t(`ui.ai_tools.tool_${tool}`);
          return (
            <div
              key={tool}
              className={`ai_tools_row ${
                row.is_enabled ? "" : "ai_tools_row--off"
              }`}
            >
              <ToggleSwitch
                isOn={row.is_enabled}
                onChange={(isOn) => {
                  setRow(tool, { ...row, is_enabled: isOn });
                }}
                ariaLabel={name}
                isDisabled={
                  isDisabled || (!row.is_enabled && !isGatewayServing)
                }
              />
              <span className="ai_tools_name">
                <ModuleIcon name={TOOL_ICONS[tool] ?? tool} size={ICON_PX} />
                {name}
              </span>
              <div className="ai_tools_cells">
                {row.is_enabled &&
                  choicesOf(tool).map((choice) => (
                    <div key={choice} className="ai_tools_cell">
                      <span className="ai_tools_cell_label">
                        {t(CHOICE_KEYS[choice])}
                      </span>
                      <Picker
                        options={
                          choice === EFFORT_KEY ? effortOptions : modelOptions
                        }
                        value={valueOf(row, choice)}
                        onChange={(value) => {
                          pick(tool, choice, value);
                        }}
                        label={t(CHOICE_KEYS[choice])}
                        isLabelHidden
                        isDisabled={isDisabled}
                      />
                    </div>
                  ))}
                {row.is_enabled && tool === CLAUDE_TOOL && (
                  <div className="ai_tools_cell ai_tools_cell--switch">
                    <span className="ai_tools_cell_label">
                      {t("ui.ai_tools.cache_time")}
                    </span>
                    <ToggleSwitch
                      isOn={row.is_cache_time_automatic !== false}
                      onChange={(isOn) => {
                        setCacheTime(row, isOn);
                      }}
                      ariaLabel={t("ui.ai_tools.cache_time")}
                      isDisabled={isDisabled}
                    />
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
      {!isGatewayServing && (
        <span className="field_hint">{t("code.gateway_not_serving")}</span>
      )}
    </div>
  );
}
