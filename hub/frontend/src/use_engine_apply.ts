import { useState } from "react";

import { apiPost, describeApplyFailure, describeError } from "./api_client";
import { isFailing, useSettledApply } from "./use_settled_apply";
import type { ReportedModule } from "./use_settled_apply";
import type {
  ApplyResult,
  LocalEngineDeviceView,
  LocalEngineSettingsUpdate,
} from "./api_types";

/** A local engine's settings, without the machine they are for. */
export type EngineSettings = Omit<LocalEngineSettingsUpdate, "device_id">;

/** The apply of a local engine's settings. */
export interface EngineApply {
  /** Whether the write runs or the machine has not reported yet. */
  isBusy: boolean;
  /** Whether the last apply settled without a failure. */
  isApplied: boolean;
  /** Why the last write was refused; null without one. */
  error: string | null;
  /** Stores the settings and restarts the engine. */
  apply: (settings: EngineSettings) => Promise<void>;
  /** Forgets the last apply's outcome. */
  clear: () => void;
}

/**
 * Store a local engine's settings, restart it, and wait until the machine
 * reports the module where the hub asks it.
 *
 * Args:
 *   deviceId: The machine the engine runs on.
 *   basePath: Where the module answers: `/agent/module/<module>`.
 *   saved: The engine's view.
 *   want: What the hub asks of the module: `running`, `stopped`, or empty.
 *   onSaved: Takes the view the stored settings give.
 *
 * Returns:
 *   The apply's state and its presses.
 */
export function useEngineApply<V extends LocalEngineDeviceView>(
  deviceId: string,
  basePath: string,
  saved: V,
  want: string,
  onSaved: (view: V) => void,
): EngineApply {
  const [isWriting, setIsWriting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const report: ReportedModule = { state: saved.state, instances: [] };
  const settle = useSettledApply(report, want);

  const apply = async (settings: EngineSettings) => {
    setIsWriting(true);
    setError(null);
    settle.clear();
    try {
      onSaved(
        await apiPost<V>(`${basePath}/set`, {
          device_id: deviceId,
          ...settings,
        }),
      );
      const result = await apiPost<ApplyResult>(`${basePath}/apply`, {
        device_id: deviceId,
      });
      if (!result.is_applied) {
        setError(describeApplyFailure(result));
        return;
      }
      settle.begin();
    } catch (cause: unknown) {
      setError(describeError(cause));
    } finally {
      setIsWriting(false);
    }
  };

  const clear = () => {
    setError(null);
    settle.clear();
  };

  return {
    isBusy: isWriting || settle.isSettling,
    isApplied: settle.isApplied && !isFailing(report),
    error,
    apply,
    clear,
  };
}
