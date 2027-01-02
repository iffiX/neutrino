import { useState } from "react";

import { DialogFrame } from "./dialog_frame";
import { Icon } from "./icon";
import { Spinner } from "./spinner";
import { apiPath, apiPost, describeError } from "../api_client";
import { t, titleText, useLanguage } from "../i18n";
import { componentTitle } from "../module_title";
import { useApiResource } from "../use_api_resource";
import { HUB_EVENT_CONFIG, HUB_EVENT_DEVICE_REPORT } from "../use_hub_events";
import type {
  DeviceModuleListView,
  ModuleAutoUpdateSetRequest,
  ModuleComponentView,
  ModuleComponentsRequest,
  ModuleVersionSetRequest,
  ModuleVersionView,
} from "../api_types";

import "./module_version_block.css";

/**
 * An installed module's version line: the version installed, the newest
 * listed where the two differ, **Update** to the newest, **Install another
 * version…**, a dialog of the listed versions newest first with **Follow the
 * tested version** at its top, and **Automatic update**, a check box in a
 * button. After it, a module of two or more components shows one such check
 * box per component. A press installs or removes that component. An
 * unsupported component's box and the last checked one cannot be pressed.
 * While a version switch runs, the line names the version the switch moves
 * to in place of the newest.
 *
 * A locked version, a module whose version follows the system or its image,
 * shows the same line with Update dead, the dialog holding its one version,
 * which cannot be pressed, and no Automatic update. On a module that moves
 * its data forward,
 * a version older than the newest run cannot be pressed, nor Follow the
 * tested version while the tested one is such a version. A failed row with
 * no version reported shows no line, Update dead and the dialog.
 */

const VERSION_PATH = "/agent/module/version";

const COMPONENTS_PATH = "/agent/module/component/set";

/** The dialog's top row: follow the tested version. */
const FOLLOW_TESTED = "";

interface ModuleVersionBlockProps {
  deviceId: string;
  module: string;
  /** The module's title in the panel's language. */
  title: string;
  /** Whether a press can be sent: the machine online and the module not in
   * transit. */
  canPress: boolean;
  /** Whether the buttons are hidden, the version line alone shown. */
  isPressHidden?: boolean;
  /** Whether a version switch runs on the module. */
  isSwitching: boolean;
  /** The module's components; empty for a module of one component. */
  components: ModuleComponentView[];
  /** Whether the module is no longer supported, its components fixed. */
  isObsolete: boolean;
  /** Called with the modules after a component was checked or unchecked. */
  onComponentsSet: (list: DeviceModuleListView) => void;
}

export function ModuleVersionBlock({
  deviceId,
  module,
  title,
  canPress,
  isPressHidden = false,
  isSwitching,
  components,
  isObsolete,
  onComponentsSet,
}: ModuleVersionBlockProps) {
  // Redrawn when the panel's language changes.
  useLanguage();
  const resource = useApiResource<ModuleVersionView>(
    apiPath(VERSION_PATH, { device_id: deviceId, module }),
    {
      invalidateOn: [
        { type: HUB_EVENT_DEVICE_REPORT, key: deviceId },
        { type: HUB_EVENT_CONFIG },
      ],
    },
  );
  const [isPicking, setIsPicking] = useState(false);
  const [busyVersion, setBusyVersion] = useState<string | null>(null);
  const [isTogglingAuto, setIsTogglingAuto] = useState(false);
  const [isSettingComponents, setIsSettingComponents] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const view = resource.data;

  if (view === null) {
    return resource.error !== null ? (
      <span className="field_error">{resource.error}</span>
    ) : null;
  }

  const isReported = view.installed !== "";
  const isNewer =
    isReported && view.newest !== "" && view.newest !== view.installed;
  const canUpdate = canPress && isNewer && !view.is_locked;
  const canPick = canPress && !isObsolete;
  const isTestedOlderThanRun = view.versions.some(
    (entry) => entry.is_tested && entry.is_older_than_run,
  );
  const switchTarget = view.chosen !== "" ? view.chosen : view.tested;
  const chosenCount = components.filter((held) => held.is_chosen).length;
  const isUpdating =
    isSwitching && isReported && switchTarget !== view.installed;

  const toggleAutoUpdate = async () => {
    setIsTogglingAuto(true);
    setError(null);
    const request: ModuleAutoUpdateSetRequest = {
      device_id: deviceId,
      module,
      is_auto_update: !view.is_auto_update,
    };
    try {
      resource.setData(
        await apiPost<ModuleVersionView>(
          `${VERSION_PATH}/auto_update/set`,
          request,
        ),
      );
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsTogglingAuto(false);
    }
  };

  const toggleComponent = async (component: ModuleComponentView) => {
    setIsSettingComponents(true);
    setError(null);
    const request: ModuleComponentsRequest = {
      device_id: deviceId,
      module,
      components: components
        .filter((held) =>
          held.id === component.id ? !held.is_chosen : held.is_chosen,
        )
        .map((held) => held.id),
    };
    try {
      onComponentsSet(
        await apiPost<DeviceModuleListView>(COMPONENTS_PATH, request),
      );
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsSettingComponents(false);
    }
  };

  const choose = async (version: string) => {
    setBusyVersion(version);
    setError(null);
    const request: ModuleVersionSetRequest = {
      device_id: deviceId,
      module,
      version,
    };
    try {
      resource.setData(
        await apiPost<ModuleVersionView>(`${VERSION_PATH}/set`, request),
      );
      setIsPicking(false);
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setBusyVersion(null);
    }
  };

  return (
    <div className="module_version">
      {isReported && (
        <span className="module_version_line mono">
          {t("ui.modules.version_installed", { version: view.installed })}
          {isUpdating ? (
            <>
              {" · "}
              <span className="module_version_updating">
                <Spinner size={11} />
                {t("ui.modules.version_updating", { version: switchTarget })}
              </span>
            </>
          ) : (
            isNewer && (
              <span className="faint">
                {" · "}
                {t("ui.modules.version_newest", { version: view.newest })}
              </span>
            )
          )}
        </span>
      )}
      {!isPressHidden && (
        <span className="module_version_buttons">
          <button
            type="button"
            className="button button--small"
            disabled={!canUpdate || busyVersion !== null}
            onClick={() => void choose(view.newest)}
          >
            {busyVersion === view.newest && !isPicking ? (
              <Spinner size={12} />
            ) : (
              <Icon name="download" size={13} />
            )}
            {t("ui.modules.update")}
          </button>
          <button
            type="button"
            className="button button--small"
            disabled={!canPick}
            onClick={() => {
              setIsPicking(true);
            }}
          >
            {t("ui.modules.install_version")}
          </button>
          {!view.is_locked && (
            <button
              type="button"
              className={
                view.is_auto_update
                  ? "button button--small module_version_auto module_version_auto--on"
                  : "button button--small module_version_auto"
              }
              aria-pressed={view.is_auto_update}
              disabled={!canPress || isTogglingAuto || isObsolete}
              onClick={() => void toggleAutoUpdate()}
            >
              <span className="module_version_box" aria-hidden="true" />
              {t("ui.modules.auto_update")}
            </button>
          )}
          {components.length > 1 &&
            components.map((component) => (
              <button
                key={component.id}
                type="button"
                className={
                  component.is_chosen
                    ? "button button--small module_version_auto module_version_auto--on"
                    : "button button--small module_version_auto"
                }
                aria-pressed={component.is_chosen}
                disabled={
                  !canPress ||
                  isSettingComponents ||
                  isObsolete ||
                  !component.is_supported ||
                  (component.is_chosen && chosenCount === 1)
                }
                onClick={() => void toggleComponent(component)}
              >
                <span className="module_version_box" aria-hidden="true" />
                {componentTitle(component)}
              </button>
            ))}
        </span>
      )}
      {error !== null && !isPicking && (
        <span className="field_error module_version_error">{error}</span>
      )}
      {isPicking && (
        <DialogFrame
          title={titleText("ui.modules.install_version_title", {
            module: title,
          })}
          icon="download"
          onClose={() => {
            setIsPicking(false);
          }}
          foot={
            <button
              type="button"
              className="button"
              onClick={() => {
                setIsPicking(false);
              }}
            >
              {t("ui.dialog.close")}
            </button>
          }
        >
          {error !== null && (
            <div className="notice notice--error">
              <Icon name="alert" size={15} />
              <div className="notice_body">{error}</div>
            </div>
          )}
          <div className="module_version_rows">
            {!view.is_locked && (
              <button
                type="button"
                className="module_version_row"
                disabled={busyVersion !== null || isTestedOlderThanRun}
                onClick={() => void choose(FOLLOW_TESTED)}
              >
                <span>{t("ui.modules.version_follow_tested")}</span>
                {view.chosen === "" && <Icon name="check" size={13} />}
              </button>
            )}
            {view.versions.map((entry) => (
              <button
                key={entry.version}
                type="button"
                className="module_version_row"
                disabled={
                  view.is_locked ||
                  entry.is_older_than_run ||
                  busyVersion !== null
                }
                onClick={() => void choose(entry.version)}
              >
                <span className="mono">{entry.version}</span>
                {entry.is_tested && (
                  <span className="badge badge--ok">
                    {t("ui.modules.version_tested")}
                  </span>
                )}
                {entry.is_untested && (
                  <span className="badge badge--warn">
                    {t("ui.modules.version_untested")}
                  </span>
                )}
                {busyVersion === entry.version && <Spinner size={12} />}
                {entry.version === view.installed && (
                  <Icon name="check" size={13} />
                )}
              </button>
            ))}
          </div>
        </DialogFrame>
      )}
    </div>
  );
}
