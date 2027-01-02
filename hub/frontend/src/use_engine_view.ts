import { useEffect, useState } from "react";

import { apiPath } from "./api_client";
import { usePolledResource } from "./use_polled_resource";
import type { ApiResource } from "./use_api_resource";
import type { LocalEngineDeviceView } from "./api_types";

/** How often the view is read while a pull or a load runs, and otherwise. */
const BUSY_POLL_INTERVAL_MS = 2000;
const IDLE_POLL_INTERVAL_MS = 5000;

/** The state of a pull that neither runs nor waits. */
const PULL_FAILED = "failed";

/**
 * One machine's view of a local engine, read again every few seconds, and
 * more often while a pull or a load runs.
 *
 * Args:
 *   basePath: Where the module answers: `/agent/module/<module>`.
 *   deviceId: The machine the engine runs on.
 *
 * Returns:
 *   The view as an API resource.
 */
export function useEngineView<V extends LocalEngineDeviceView>(
  basePath: string,
  deviceId: string,
): ApiResource<V> {
  const [isBusy, setIsBusy] = useState(false);
  const resource = usePolledResource<V>(
    apiPath(basePath, { device_id: deviceId }),
    isBusy ? BUSY_POLL_INTERVAL_MS : IDLE_POLL_INTERVAL_MS,
  );
  const saved = resource.data;

  useEffect(() => {
    setIsBusy(
      saved !== null &&
        (saved.pulls.some((pull) => pull.state !== PULL_FAILED) ||
          saved.models.some((model) => model.is_loading)),
    );
  }, [saved]);

  return resource;
}
