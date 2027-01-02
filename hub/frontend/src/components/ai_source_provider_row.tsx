import { useState } from "react";
import type { ReactNode } from "react";

import { AiSourceRow } from "./ai_source_row";
import { Icon } from "./icon";
import { StatusDot } from "./status_dot";
import { ToggleSwitch } from "./toggle_switch";
import { endpointName } from "../ai_provider_labels";
import { apiPost, describeError } from "../api_client";
import { t, titleText, useLanguage } from "../i18n";
import { useConfirm } from "../use_confirm";
import type { AiProviderView } from "../api_types";

interface AiSourceProviderRowProps {
  /** The provider as stored. */
  value: AiProviderView;
  /** The switch as the panel's draft has it. */
  isEnabled: boolean;
  /** The grip inside a merged level, null outside one. */
  grip: ReactNode;
  isBusy: boolean;
  onToggle: (isEnabled: boolean) => void;
  onEdit: () => void;
  onDeleted: () => void;
}

/** A stored provider's row: its address over its models, its status, its
 * switch, and the ways to edit it and delete it. */
export function AiSourceProviderRow({
  value,
  isEnabled,
  grip,
  isBusy,
  onToggle,
  onEdit,
  onDeleted,
}: AiSourceProviderRowProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const confirm = useConfirm();
  const [isDeleting, setIsDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const hasToken = value.secret_id !== null;
  const address =
    value.base_url.length > 0 ? value.base_url : t("ui.ai.default_endpoint");
  const models = value.models
    .map((model) => (model.alias.length > 0 ? model.alias : model.name))
    .join(", ");
  const switchLabel = isEnabled
    ? t("ui.ai.serving_label")
    : t("ui.ai.not_serving_label");

  const handleDelete = async () => {
    setIsDeleting(true);
    setError(null);
    try {
      await apiPost("/hub/ai/provider/remove", { provider_id: value.id });
      onDeleted();
    } catch (cause: unknown) {
      setError(describeError(cause));
      setIsDeleting(false);
    }
  };

  const askDelete = () => {
    confirm.ask({
      title: titleText("ui.ai.provider_delete_title", { name: value.name }),
      body: t("ui.ai.provider_delete_body"),
      confirmLabel: t("ui.ai.delete"),
      onConfirm: () => void handleDelete(),
    });
  };

  return (
    <AiSourceRow
      grip={grip}
      tag={value.kind}
      name={value.name}
      detail={value.endpoint.length > 0 ? endpointName(value.endpoint) : ""}
      middle={
        <>
          <span className="ai_source_address mono" title={address}>
            {address}
          </span>
          {models.length > 0 && (
            <span className="ai_source_models mono" title={models}>
              {models}
            </span>
          )}
        </>
      }
      status={
        !hasToken ? (
          <StatusDot tone="warn" label={t("state.no_key")} />
        ) : value.is_enabled ? (
          <StatusDot tone="ok" label={t("state.serving")} />
        ) : (
          <StatusDot tone="idle" label={t("ui.ai.not_serving_label")} />
        )
      }
      actions={
        <>
          <span
            className="ai_source_switch"
            title={hasToken ? switchLabel : t("ui.ai.needs_token")}
          >
            <ToggleSwitch
              isOn={isEnabled}
              isDisabled={!hasToken || isBusy}
              ariaLabel={switchLabel}
              onChange={onToggle}
            />
          </span>
          <button
            type="button"
            className="button button--ghost button--small"
            disabled={isBusy || isDeleting}
            onClick={onEdit}
          >
            <Icon name="edit" size={13} />
            {t("ui.ai.edit")}
          </button>
          <button
            type="button"
            className="button button--ghost button--small button--danger"
            disabled={isBusy || isDeleting}
            onClick={askDelete}
          >
            <Icon name="trash" size={13} />
            {t("ui.ai.delete")}
          </button>
          {confirm.modal}
        </>
      }
      error={error}
    />
  );
}
