import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { AiSourceRow } from "./ai_source_row";
import { StatusDot } from "./status_dot";
import { t, useLanguage } from "../i18n";
import { moduleTitle } from "../module_title";
import type { AiEngineProviderView } from "../api_types";

interface AiSourceEngineRowProps {
  value: AiEngineProviderView;
  /** The grip inside a merged level, null outside one. */
  grip: ReactNode;
}

/** The row of a provider the hub generates from a machine's engine: its
 * machine, its models, and a link to the machine's Models panel. */
export function AiSourceEngineRow({ value, grip }: AiSourceEngineRowProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const models = value.models.join(", ");
  return (
    <AiSourceRow
      grip={grip}
      tag={moduleTitle(value.module, value.module)}
      name={value.name}
      detail=""
      middle={
        <span className="ai_source_models mono" title={models}>
          {models}
        </span>
      }
      status={<StatusDot tone="ok" label={t("state.serving")} />}
      actions={
        <Link
          to={engineModelsPath(value)}
          className="button button--ghost button--small"
        >
          {t("ui.ai.engine_models")}
        </Link>
      }
      error={null}
    />
  );
}

/** The machine page on the engine's tab, with its Models panel open. */
function engineModelsPath(provider: AiEngineProviderView): string {
  return `/agents/${encodeURIComponent(provider.device_id)}?module=${provider.module}&configure=1`;
}
