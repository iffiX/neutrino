import type {
  HubReleaseView,
  HubUpdateDownload,
  HubUpdateProgress,
} from "../hub/frontend/src/api_types";
import { DEMO_RELEASE, DEMO_UPDATE_SAMPLE } from "./demo_fixtures";

/**
 * A running update of the hub, for looking at the update dialog's download.
 * The numbers move from the page's opening on, and start over near the end.
 */

const MEBIBYTE = 1024 * 1024;
const FROM_VERSION = "0.7.9";
const TO_VERSION = "0.7.10";
const FILE = `neutrino-hub_${TO_VERSION}_amd64.deb`;
const TOTAL_BYTES = 156 * MEBIBYTE;
// The share of the file the download starts over at.
const LAST_SHARE = 0.97;
// How long a slow line runs with each number of connections.
const RAMP_MS = 4000;
const RAMP_CONNECTIONS = [4, 8, 16];

export const DEMO_UPDATE_TASK = "demo_update";

// The release site of each edition.
const INTERNATIONAL_SITE = "github.com";
const MAINLAND_SITE = "cnb.cool";

interface UpdateSample {
  /** One connection's speed, in bytes per second. */
  speedBytes: number;
  isSlow: boolean;
  /** How long bytes arrive before they stop, null for a download that goes on. */
  stallsAfterMs: number | null;
}

const SAMPLES: Record<string, UpdateSample> = {
  one: {
    speedBytes: 5.1 * MEBIBYTE,
    isSlow: false,
    stallsAfterMs: null,
  },
  sixteen: {
    speedBytes: 58 * 1024,
    isSlow: true,
    stallsAfterMs: null,
  },
  stalled: {
    speedBytes: 4.6 * MEBIBYTE,
    isSlow: false,
    stallsAfterMs: 4000,
  },
  installing: {
    speedBytes: 5.1 * MEBIBYTE,
    isSlow: false,
    stallsAfterMs: null,
  },
};

/** Whether the demo opens on an update whose install has started. */
export const IS_INSTALLING_DEMO = DEMO_UPDATE_SAMPLE === "installing";

/** Whether the demo opens on a running update. */
export const IS_UPDATE_DEMO = DEMO_UPDATE_SAMPLE in SAMPLES;

/** The installing update, as the page reads it once the staging ended. */
export const DEMO_INSTALLING: HubUpdateProgress = {
  stage: "installing",
  from_version: FROM_VERSION,
  to_version: TO_VERSION,
  finished_at: "",
};

let isStopped = false;

/** End the running update, as Cancel does. */
export function stopDemoUpdate(): void {
  isStopped = true;
}

/** The Settings page's release view, with the running update when asked. */
export function demoRelease(isInternational: boolean): HubReleaseView {
  const sample = SAMPLES[DEMO_UPDATE_SAMPLE];
  if (sample === undefined || isStopped) {
    return DEMO_RELEASE;
  }
  return {
    ...DEMO_RELEASE,
    current: FROM_VERSION,
    task_id: DEMO_UPDATE_TASK,
    download: demoDownload(sample, isInternational),
    update: {
      stage: "preparing",
      from_version: FROM_VERSION,
      to_version: TO_VERSION,
      started_at: new Date(performance.timeOrigin).toISOString(),
      finished_at: "",
      reason: "",
      output: "",
      steps: [],
    },
  };
}

/** The staging task's lines, as the task's socket sends them. */
export function demoUpdateLines(isInternational: boolean): string {
  const sample = SAMPLES[DEMO_UPDATE_SAMPLE];
  if (sample === undefined) {
    return "";
  }
  const lines = [`downloading ${FILE}  156 MB`];
  const site = isInternational ? INTERNATIONAL_SITE : MAINLAND_SITE;
  lines.push(`hub: fetching ${FILE} from ${site}`);
  if (IS_INSTALLING_DEMO) {
    lines.push(
      "checked",
      `rollback package ${FROM_VERSION} ready`,
      "installing; the panel restarts now",
    );
  }
  return `${lines.join("\n")}\n`;
}

function demoDownload(
  sample: UpdateSample,
  isInternational: boolean,
): HubUpdateDownload {
  const elapsedMs = Math.min(
    performance.now(),
    sample.stallsAfterMs ?? Number.POSITIVE_INFINITY,
  );
  const connections = sample.isSlow
    ? (RAMP_CONNECTIONS[Math.floor(elapsedMs / RAMP_MS)] ?? 16)
    : 1;
  const speed = sample.speedBytes * connections;
  const span = TOTAL_BYTES * LAST_SHARE;
  return {
    site: isInternational ? INTERNATIONAL_SITE : MAINLAND_SITE,
    received_bytes: Math.round(((elapsedMs / 1000) * speed) % span),
    total_bytes: TOTAL_BYTES,
    speed_bytes: Math.round(speed * (1 + 0.06 * Math.sin(elapsedMs / 900))),
    connections,
  };
}
