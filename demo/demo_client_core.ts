import qrcode from "qrcode-generator";

import { textField } from "./demo_hub";
import type { DemoHub } from "./demo_hub";
import type { AppView, OverlayRoutesView } from "../hub/frontend/src/api_types";
import {
  DEMO_AGENT_PORT,
  DEMO_CHMLFRP,
  DEMO_CLOUDFLARE,
  DEMO_DDNS,
  DEMO_FRPS,
  DEMO_HUB_ADDRESS,
  DEMO_HUB_VERSION,
  DEMO_OPENFRP,
  DEMO_RELAY,
  DEMO_SAKURAFRP,
  DEMO_TAILSCALE_ADDRESS,
  DEMO_TAILSCALE_CLIENT_ADDRESS,
  DEMO_WAN_ADDRESS,
  DEMO_LAB_APP_ID,
  DEMO_LAB_APP_PORT,
  DEMO_LAB_APP_TITLE,
  DEMO_LAB_DEVICE_HOSTNAME,
  DEMO_LAB_DEVICE_ID,
  DEMO_LAB_HUB_ADDRESS,
  DEMO_LAB_HUB_ID,
  DEMO_LAB_METRICS_SEED,
  DEMO_NETBIRD_ADDRESS,
  DEMO_SAMPLE_HUB_LINK,
  DEMO_UPDATE_SAMPLE,
  sample,
} from "./demo_fixtures";
import { DEMO_ACCOUNT } from "./demo_modules";
import { rangeOf, routesView } from "./demo_ranges";
import { DemoShell } from "./demo_shell";
import { CODING_AGENT_TOOLS } from "../hub/frontend/src/ai_tool_rows";
import { demoWord } from "./demo_words";
import type { DemoWordKey } from "./demo_words";

/**
 * The fake core of the client page: the one state document the page draws,
 * and the page's routes over it. It reads the fake hub and writes back what a
 * real client's actions would move on the hub.
 */

const DEMO_HUB_ID = "hub_home";
const DEMO_OFFICE_HUB_ID = "hub_office";
const DEMO_OFFICE_HOST = "office.example.org";
const DEMO_OFFICE_FRP_ADDRESS = "frp-office.example.net:41238";
const DEMO_EASYTIER_HUB_ADDRESS = "10.144.0.1";
const DEMO_OFFICE_EASYTIER_ADDRESS = "10.144.0.2";
const JOB_MS = 700;
const OVERLAY_CONNECT_MS = 1800;
const MOUNT_MS = 1400;
const LAB_CONNECT_MS = 1400;
const SHELL_OPEN_MS = 120;
const CLEAR_QUIET_MS = 500;
const TERMINAL_KEPT_CHARS = 100_000;
const TERMINAL_FONT_DEFAULT = 13;
const TERMINAL_FONT_MIN = 8;
const TERMINAL_FONT_MAX = 24;
// The client's AI tools on at first.
const AI_TOOLS_ON = ["claude", "codex", "gemini", "opencode"];

// How often the session's heartbeat comes, and how many the Details page keeps.
const HEARTBEAT_MS = 20_000;
const HEARTBEATS_KEPT = 30;
// The heartbeats' round trips against the path's p50, one lost.
const HEARTBEAT_SHAPE = [
  1,
  0.95,
  0.9,
  1.1,
  1,
  1.05,
  2.4,
  1,
  0.92,
  1,
  1.08,
  1,
  1.3,
  0.97,
  0.9,
  1,
  1.15,
  1.05,
  1,
  0.9,
  null,
  1.1,
  1,
  0.94,
  1,
  1.05,
  1,
  0.92,
  1,
  1,
];
// How long the home hub's session has lasted when the page opens, what it
// has carried, and what each heartbeat adds.
const HOME_SESSION_S = 3 * 3600 + 12 * 60;
const HOME_SESSION_UP_BYTES = 1_200_000_000;
const HOME_SESSION_DOWN_BYTES = 8_400_000_000;
const HEARTBEAT_DOWN_BYTES = 3_100_000;
const HEARTBEAT_UP_BYTES = 420_000;
const HOME_USAGE_FEATURES: Record<string, number> = {
  apps: 6_100_000_000,
  desktops: 2_300_000_000,
  files: 900_000_000,
  ai: 210_000_000,
  terminals: 40_000_000,
  panel: 20_000_000,
};
// The apps opened through the home hub today, their bytes summing to the
// apps feature's.
const HOME_USAGE_APPS: { name: string; machine: string; bytes: number }[] = [
  {
    name: "ComfyUI",
    machine: sample("我的台式机", "My desktop"),
    bytes: 2_400_000_000,
  },
  {
    name: "VS Code",
    machine: sample("我的台式机", "My desktop"),
    bytes: 1_300_000_000,
  },
  {
    name: "Gitea",
    machine: sample("书房小主机", "Study mini PC"),
    bytes: 820_000_000,
  },
  {
    name: "code-server",
    machine: sample("笔记本", "Laptop"),
    bytes: 560_000_000,
  },
  {
    name: "Ayakaleaf",
    machine: sample("书房小主机", "Study mini PC"),
    bytes: 380_000_000,
  },
  {
    name: sample("思源笔记", "SiYuan"),
    machine: sample("书房小主机", "Study mini PC"),
    bytes: 240_000_000,
  },
  {
    name: "Hermes WebUI",
    machine: sample("书房小主机", "Study mini PC"),
    bytes: 160_000_000,
  },
  {
    name: "CloudCLI",
    machine: sample("我的台式机", "My desktop"),
    bytes: 110_000_000,
  },
  { name: "Codeg", machine: sample("笔记本", "Laptop"), bytes: 70_000_000 },
  {
    name: "AstrBot",
    machine: sample("客厅电脑", "Living room PC"),
    bytes: 60_000_000,
  },
];
const HOME_USAGE_PATHS: Record<string, number> = {
  lan: 8_900_000_000,
  sakurafrp: 620_000_000,
  tailscale: 140_000_000,
  netbird: 80_000_000,
};
// The office hub: when it was last connected, the wait between its rounds,
// and how long a round dials.
const OFFICE_LAST_CONNECTED_S = 2 * 3600 + 7 * 60;
const OFFICE_WAIT_S = 30;
const OFFICE_ROUND_MS = 10_000;
// The home hub's last test: when it ran, how long it took, and its traffic.
const HOME_TEST_AGO_S = 2 * 3600 + 40 * 60;
const HOME_TEST_TOOK_S = 160;
const TEST_TRAFFIC_MB = 10;
// How a test runs here: its tick, and the time one path takes in full and
// when only its handshake is tried.
const TEST_TICK_MS = 200;
const TEST_PATH_MS = 2400;
const TEST_REACH_PATH_MS = 700;
// How far each number of a new test strays from the sample.
const TEST_SPREAD = 0.06;
// The newer client the release sites name: the hub's version, one patch on.
const CLIENT_UPDATE_VERSION = DEMO_HUB_VERSION.replace(/(\d+)$/, (patch) =>
  String(Number(patch) + 1),
);
const CLIENT_CHECK_MS = 1200;
// A client's package: its size, its speed, how often its numbers move, how
// long a stalled one arrives, and how long its installer runs after it.
const CLIENT_PACKAGE_BYTES = 104e6;
const CLIENT_PACKAGE_SPEED = 6.2e6;
const CLIENT_DOWNLOAD_TICK_MS = 500;
const CLIENT_STALL_AFTER_MS = 4000;
const CLIENT_STALL_SEEN_MS = 5000;
const CLIENT_INSTALL_MS = 2400;
const REPORT_FORMAT = "neutrino-path-test/1";
// The longest a test's round trip is waited for, RoundTripTimeout.
const ROUND_TRIP_TIMEOUT_MS = 3000;
const REPORT_IDLE_ROUND_TRIPS = 200;
const REPORT_LOAD_SECONDS = 10;

// The paths in the order a round ranks them, best first.
const PATH_RANKS: Record<string, number> = {
  lan: 1,
  direct: 2,
  ddns: 2,
  netbird: 3,
  easytier: 3,
  tailscale: 3,
  ssh_relay: 4,
  frps: 4,
  sakurafrp: 4,
  openfrp: 4,
  chmlfrp: 4,
  cloudflare: 4,
};
const OVERLAY_PATHS = new Set(["netbird", "easytier", "tailscale"]);
// The hub's address on each virtual network, and this client's once on it.
const OVERLAY_HUB_ADDRESSES: Record<string, string> = {
  netbird: DEMO_NETBIRD_ADDRESS,
  easytier: DEMO_EASYTIER_HUB_ADDRESS,
  tailscale: DEMO_TAILSCALE_ADDRESS,
};
// The routes each hub's network offers: the home hub's LAN, which this
// machine's Wi-Fi also holds, and the office hub's LAN.
const HOME_OFFERED_ROUTES = [rangeOf(DEMO_HUB_ADDRESS)];
const OFFICE_OFFERED_ROUTES = ["10.30.0.0/24"];
// The machine's own Wi-Fi, by its system.
const CLIENT_WIFI_NETWORK = rangeOf(DEMO_HUB_ADDRESS);
const CLIENT_WIFI_NAMES: Record<string, string> = {
  android: "wlan0",
  linux: "wlp2s0",
};
const CLIENT_WIFI_NAME_DEFAULT = "Wi-Fi";
const OVERLAY_CLIENT_ADDRESSES: Record<string, string> = {
  netbird: DEMO_NETBIRD_ADDRESS.replace(/\d+$/, "77"),
  easytier: "10.144.0.77",
  tailscale: DEMO_TAILSCALE_CLIENT_ADDRESS,
};
const FRP_PROVIDERS: Record<string, string> = {
  sakurafrp: "SakuraFrp",
  openfrp: "OpenFrp",
  chmlfrp: "ChmlFrp",
};

/**
 * What a test measures on one path here: the handshake, p50, p95, p99,
 * jitter, timeouts, down, up, the loss down and up, and the p95 idle, under
 * download and under upload. Null is a figure past the timeout: the SSH
 * relay lost 3% of its round trips, so its p99 is past it.
 */
const PATH_SAMPLES: Record<string, (number | null)[]> = {
  lan: [3, 1.1, 2.6, 4.8, 0.4, 0, 812, 640, 0, 0, 2.6, 9.5, 7.2],
  direct: [38, 31, 44, 63, 4.1, 0, 94, 38, 0.2, 0.1, 44, 180, 96],
  ddns: [40, 32, 45, 66, 4.3, 0, 92, 37, 0.2, 0.1, 45, 185, 98],
  netbird: [52, 33, 49, 78, 5.2, 0, 71, 35, 0.3, 0.2, 49, 210, 120],
  easytier: [61, 36, 55, 90, 6, 0, 58, 30, 0.4, 0.2, 55, 240, 150],
  tailscale: [48, 30, 46, 72, 4.8, 0, 76, 36, 0.3, 0.2, 46, 200, 110],
  ssh_relay: [180, 142, 198, null, 24, 3, 11, 6.2, 1.8, 1.2, 198, 690, 510],
  frps: [72, 44, 70, 118, 8, 0.2, 36, 18, 0.3, 0.2, 70, 300, 190],
  sakurafrp: [96, 58, 91, 160, 12, 0.5, 18, 9.6, 0.6, 0.4, 91, 420, 260],
  openfrp: [88, 52, 84, 150, 11, 0.5, 22, 11, 0.5, 0.3, 84, 380, 240],
  chmlfrp: [92, 55, 88, 155, 11, 0.5, 20, 10, 0.5, 0.4, 88, 400, 250],
  cloudflare: [210, 82, 118, 176, 9, 0, 6.1, 7.4, 0.2, 0.1, 118, 520, 340],
};

/** One path a hub has, before the client's switch and the round's result. */
interface DemoClientDownload {
  site: string;
  received_bytes: number;
  total_bytes: number;
  speed_bytes: number;
}

interface DemoPathBase {
  path: string;
  address: string;
  node: string;
  ipVersion: number;
  /** What every dial of the path meets, empty for a path that answers. */
  failure: string;
}

/** What a path did in a round or a test. */
interface DemoPathResult {
  result: string;
  handshake_ms: number | null;
}

/** One heartbeat: when its ping went, and its round trip. */
interface DemoHeartbeat {
  at: number;
  rtt_ms: number | null;
}

/** A path of a finished test, in the shape of the state document. */
type DemoTestPath = Record<string, unknown> & { path: string; result: string };

interface DemoTest {
  traffic_mb: number;
  round_trip_timeout_ms: number;
  started_at: number;
  finished_at: number;
  is_reach_only: boolean;
  paths: DemoTestPath[];
}

interface DemoTestRun {
  traffic_mb: number;
  started_at: number;
  is_reach_only: boolean;
  paths: { path: string; stage: string; progress: number }[];
  done: DemoTestPath[];
  timer: number;
}

/** What the client keeps of one hub for its Details page and Configure. */
interface DemoHubRecord {
  offPaths: Set<string>;
  results: Map<string, DemoPathResult>;
  winner: string;
  lastRoundAt: number | null;
  beats: DemoHeartbeat[];
  test: DemoTest | null;
  testRun: DemoTestRun | null;
}

function nowSeconds(): number {
  return Date.now() / 1000;
}

/** One account's key file, under the sample home `~`. */
function sshKeyFile(host: string, account: string): string {
  return `~/.ssh/neutrino/${host}_${account}`;
}

function hostPort(url: string): string {
  return url.replace(/^[a-z]+:\/\//, "");
}

/** A sample number, strayed a little for a test run here. */
function strayed(value: number): number;
function strayed(value: number | null): number | null;
function strayed(value: number | null): number | null {
  if (value === null) {
    return null;
  }
  const factor = 1 + (Math.random() * 2 - 1) * TEST_SPREAD;
  return Math.round(value * factor * 10) / 10;
}

/** A test's numbers of one path, from its sample. */
function testNumbers(path: string, isFresh: boolean): Record<string, unknown> {
  const sample = (PATH_SAMPLES[path] ?? PATH_SAMPLES.direct ?? []).map(
    (value) => (isFresh ? strayed(value) : value),
  );
  const [
    handshake,
    p50,
    p95,
    p99,
    jitter,
    timeouts,
    down,
    up,
    downLoss,
    upLoss,
    idle,
    download,
    upload,
  ] = sample;
  return {
    handshake_ms: handshake,
    rtt_p50_ms: p50,
    rtt_p95_ms: p95,
    rtt_p99_ms: p99,
    jitter_ms: jitter,
    timeout_pct: timeouts,
    down_mbps: down,
    up_mbps: up,
    down_loss_pct: downLoss,
    up_loss_pct: upLoss,
    loaded_rtt_p95_ms: { idle, download, upload },
  };
}

/** The heartbeats of the last 10 minutes around a round trip, the newest now. */
function heartbeats(rttMs: number): DemoHeartbeat[] {
  const now = nowSeconds();
  return HEARTBEAT_SHAPE.map((shape, index) => ({
    at: now - (HEARTBEAT_SHAPE.length - 1 - index) * (HEARTBEAT_MS / 1000),
    rtt_ms: shape === null ? null : Math.round(rttMs * shape * 10) / 10,
  }));
}

/** The day of a moment, as the report writes it. */
function reportDate(at: number): string {
  const day = new Date(at * 1000);
  const month = String(day.getMonth() + 1).padStart(2, "0");
  const date = String(day.getDate()).padStart(2, "0");
  return `${day.getFullYear()}-${month}-${date}`;
}

/** The running state of an app, by app id. */
interface DemoAppRun {
  job: string;
  isInUse: boolean;
  ports: Record<string, number>;
}

/** A share mounted or being mounted. */
interface DemoMount {
  record_id: string;
  hub_id: string;
  entry_id: string;
  path: string;
  state: string;
  is_attached: boolean;
  code: string;
  params: Record<string, unknown>;
}

/** A machine with SSH, as the SSH page lists it. */
interface DemoSshMachine {
  hub_id: string;
  device_id: string;
  name: string;
  host: string;
  is_healthy: boolean;
  accounts: { account: string; local_port: number; key_file: string }[];
}

/** A host outside the hubs, reached through a machine with SSH. */
interface DemoJumpHost {
  name: string;
  host: string;
  port: number;
  account: string;
  key_file: string;
  via_hub_id: string;
  via_device_id: string;
}

/** A local port carried to a host and a port through a machine or a jump host. */
interface DemoSshForward {
  name: string;
  local_port: number;
  target_host: string;
  target_port: number;
  via_kind: "machine" | "jump";
  via_hub_id: string;
  via_device_id: string;
  via_account: string;
  via_jump: string;
  is_autostart: boolean;
  state: "running" | "stopped" | "failing";
  code: string;
  params: Record<string, unknown>;
}

const DEMO_SSH_SECOND_ACCOUNT = "lab";
/** The machine the sample jump hosts go through, on the home hub. */
const DEMO_SSH_VIA: DemoSshMachine = {
  hub_id: DEMO_HUB_ID,
  device_id: "dev_lab_server",
  name: "lab-server",
  host: "lab-server",
  is_healthy: true,
  accounts: [
    {
      account: DEMO_ACCOUNT,
      local_port: 52022,
      key_file: sshKeyFile("lab-server", DEMO_ACCOUNT),
    },
    {
      account: DEMO_SSH_SECOND_ACCOUNT,
      local_port: 52023,
      key_file: sshKeyFile("lab-server", DEMO_SSH_SECOND_ACCOUNT),
    },
  ],
};
const DEMO_JUMP_ACCOUNT = "alice";
const DEMO_JUMP_DOMAIN = "example.edu";
const DEMO_JUMP_NAMES = ["gpu1", "gpu2", "login"];
const SSH_PORT = 22;
/** The local ports another program holds on the demo's machine. */
const DEMO_BUSY_PORTS = [5432];
const FORWARD_PORT_IN_USE = "ssh_forward_port_in_use";
const SSH_APP_PREFIX = "ssh_server_";

/**
 * The machine's one virtual network: the hub whose network it is, the home
 * hub's chosen engine, and where it stands.
 */
interface DemoOverlay {
  hubId: string;
  network: string;
  state: "off" | "on";
  address: string;
  job: string;
}

/** A shell the page has open. A viewer's own shell is listed nowhere. */
interface DemoTerminal {
  terminalId: string;
  sessionId: string;
  hubId: string;
  deviceId: string;
  title: string;
  isViewer: boolean;
  isPersistent: boolean;
  isShared: boolean;
  isDropping: boolean;
  kept: string;
  shell: DemoShell;
}

/** The machine the client runs on: its system, and its name when it is not the client row's. */
export interface DemoClientMachine {
  os: string;
  arch: string;
  name: string;
}

const DEMO_PHONE: DemoClientMachine = {
  os: "android",
  arch: "arm64",
  name: "",
};

/** A request the page sends, as its bridge passes it on. */
export interface DemoClientRequest {
  path: string;
  body: Record<string, unknown> | null;
}

type DemoStateListener = (state: unknown) => void;

function base64(text: string): string {
  let binary = "";
  for (const byte of new TextEncoder().encode(text)) {
    binary += String.fromCharCode(byte);
  }
  return btoa(binary);
}

export class DemoClientCore {
  private readonly listeners = new Set<DemoStateListener>();
  // The home hub's paths as the last round saw them; empty before the first.
  private homePaths = "";
  private readonly runs = new Map<string, DemoAppRun>();
  private readonly mounts: DemoMount[] = [];
  private readonly terminals = new Map<string, DemoTerminal>();
  private readonly desktopJobs = new Map<string, string>();
  private readonly openViewers = new Set<string>();
  private readonly overlay: DemoOverlay = {
    hubId: DEMO_HUB_ID,
    network: "netbird",
    state: "off",
    address: "",
    job: "",
  };
  private clientId: string;
  private isJoined = true;
  private isLabJoined = false;
  private isLabConnected = false;
  private isLabLeaving = false;
  private isRefreshing = false;
  private isLeaving = false;
  private isExit = false;
  private isOfficeJoined = true;
  private isOfficeLeaving = false;
  private isOfficeDialling = false;
  private officeNextRoundAt = 0;
  private autoConnectHubId = DEMO_HUB_ID;
  private readonly records = new Map<string, DemoHubRecord>();
  private readonly homeConnectedAt = nowSeconds() - HOME_SESSION_S;
  private labConnectedAt: number | null = null;
  private sessionUpBytes = HOME_SESSION_UP_BYTES;
  private sessionDownBytes = HOME_SESSION_DOWN_BYTES;
  private readonly usageFeatures = { ...HOME_USAGE_FEATURES };
  private readonly usageApps = HOME_USAGE_APPS.map((app) => ({ ...app }));
  private readonly usagePaths = { ...HOME_USAGE_PATHS };
  /** The page the client opens on, empty for its first. */
  startPage = "";
  private updateJob = "";
  private updateVersion = "";
  private updateCheckedAt: number | null = null;
  private updateDownload: DemoClientDownload | null = null;
  private updateTimer = 0;
  private language = "zh-CN";
  private theme = "light";
  private serial = 0;
  private clipboard = "";
  private terminalFontSize = TERMINAL_FONT_DEFAULT;
  private isSshIncludeEnabled = true;
  private isOverlayRoutesWanted = false;
  private readonly jumpHosts: DemoJumpHost[] = DEMO_JUMP_NAMES.map((name) => ({
    name,
    host: `${name}.${DEMO_JUMP_DOMAIN}`,
    port: SSH_PORT,
    account: DEMO_JUMP_ACCOUNT,
    key_file: "",
    via_hub_id: DEMO_SSH_VIA.hub_id,
    via_device_id: DEMO_SSH_VIA.device_id,
  }));

  private readonly forwards: DemoSshForward[] = [
    {
      name: "jupyter",
      local_port: 8888,
      target_host: "127.0.0.1",
      target_port: 8888,
      via_kind: "machine",
      via_hub_id: DEMO_SSH_VIA.hub_id,
      via_device_id: DEMO_SSH_VIA.device_id,
      via_account: DEMO_ACCOUNT,
      via_jump: "",
      is_autostart: true,
      state: "running",
      code: "",
      params: {},
    },
    {
      name: "grafana",
      local_port: 3000,
      target_host: "10.8.0.21",
      target_port: 3000,
      via_kind: "jump",
      via_hub_id: "",
      via_device_id: "",
      via_account: "",
      via_jump: "login",
      is_autostart: false,
      state: "running",
      code: "",
      params: {},
    },
    {
      name: "postgres",
      local_port: 5432,
      target_host: "127.0.0.1",
      target_port: 5432,
      via_kind: "machine",
      via_hub_id: DEMO_SSH_VIA.hub_id,
      via_device_id: DEMO_SSH_VIA.device_id,
      via_account: DEMO_ACCOUNT,
      via_jump: "",
      is_autostart: true,
      state: "failing",
      code: FORWARD_PORT_IN_USE,
      params: {},
    },
    {
      name: "notebook",
      local_port: 8890,
      target_host: "10.8.0.30",
      target_port: 8888,
      via_kind: "jump",
      via_hub_id: "",
      via_device_id: "",
      via_account: "",
      via_jump: "old-login",
      is_autostart: false,
      state: "stopped",
      code: "",
      params: {},
    },
  ];

  constructor(
    private readonly hub: DemoHub,
    private readonly machine: DemoClientMachine = DEMO_PHONE,
  ) {
    this.clientId = hub.firstClientId();
    if (DEMO_UPDATE_SAMPLE.startsWith("client")) {
      this.showClientUpdate();
    }
    if (hub.isWayOn(this.overlay.network)) {
      this.overlay.state = "on";
      this.overlay.address = OVERLAY_CLIENT_ADDRESSES.netbird ?? "";
    }
    hub.onChange(() => {
      this.dropGoneApps();
      this.roundOnNewPaths();
      this.push();
    });
    this.startHome();
    this.waitForOfficeRound();
    window.setInterval(() => this.heartbeat(), HEARTBEAT_MS);
  }

  /** Calls a listener with every new state document. */
  onState(listener: DemoStateListener): void {
    this.listeners.add(listener);
  }

  /**
   * Returns the reply to a request of the page.
   *
   * Args:
   *   request: The page's path and body.
   *
   * Returns:
   *   The whole state, or `{code}` for a refusal.
   */
  request(request: DemoClientRequest): unknown {
    const pathname = request.path.split("?")[0] ?? "";
    const body = request.body ?? {};
    switch (pathname) {
      case "/api/state":
        return this.state();
      case "/api/refresh":
        return this.refresh();
      case "/api/app/use":
        return this.useApp(textField(body, "app_id"));
      case "/api/app/stop":
        return this.stopApp(textField(body, "app_id"));
      case "/api/app/open":
        return this.openApp(textField(body, "app_id"));
      case "/api/app/set":
        return this.setPorts(body);
      case "/api/panel/open":
        this.notify("panel_notice");
        return this.state();
      case "/api/leave":
        return this.leave(textField(body, "hub_id"));
      case "/api/join":
        return this.join(textField(body, "link"));
      case "/api/overlay/pick":
        if (textField(body, "hub_id") === DEMO_HUB_ID) {
          this.overlay.network = textField(body, "provider");
        }
        return this.pushed();
      case "/api/overlay/connect":
        return this.connectOverlay(textField(body, "hub_id"));
      case "/api/overlay/cancel":
        this.overlay.job = "";
        return this.pushed();
      case "/api/overlay/disconnect":
        return this.disconnectOverlay();
      case "/api/hub/config":
        return this.configureHub(body);
      case "/api/test/start":
        return this.startTest(
          textField(body, "hub_id"),
          Number(body.traffic_mb) || TEST_TRAFFIC_MB,
        );
      case "/api/test/export":
        return this.exportTest(textField(body, "hub_id"));
      case "/api/client/check":
        return this.checkClient();
      case "/api/client/update":
        return this.updateClient();
      case "/api/client/update/stop":
        return this.stopClientUpdate();
      case "/api/services/rdp":
        return this.desktopAction(body);
      case "/api/services/file":
        return this.fileAction(body);
      case "/api/services/ai":
        return this.state();
      case "/api/exit/set":
        this.isExit = !this.isExit;
        return this.pushed();
      case "/api/settings/set":
        this.language = textField(body, "language") || this.language;
        this.theme = textField(body, "theme") || this.theme;
        if (typeof body.is_ssh_include_enabled === "boolean") {
          this.isSshIncludeEnabled = body.is_ssh_include_enabled;
        }
        if (typeof body.is_overlay_routes_wanted === "boolean") {
          this.isOverlayRoutesWanted = body.is_overlay_routes_wanted;
        }
        return this.pushed();
      case "/api/ssh/jump/set":
        return this.setJumpHost(body);
      case "/api/ssh/jump/remove":
        return this.removeJumpHost(textField(body, "name"));
      case "/api/ssh/forward/set":
        return this.setForward(body);
      case "/api/ssh/forward/remove":
        return this.removeForward(textField(body, "name"));
      case "/api/ssh/forward/start":
        return this.runForward(textField(body, "name"), true);
      case "/api/ssh/forward/stop":
        return this.runForward(textField(body, "name"), false);
      case "/api/terminal/open":
        return this.openTerminal(body);
      case "/api/terminal/input":
        return this.terminalInput(body);
      case "/api/terminal/resize":
        return this.terminalResize(body);
      case "/api/terminal/persist":
        return this.terminalPersist(body);
      case "/api/terminal/clear":
        return this.terminalClear(body);
      case "/api/terminal/close":
        return this.terminalClose(body);
      case "/api/terminal/stop":
        return this.terminalStop(body);
      case "/api/terminal/font":
        this.terminalFontSize = Math.max(
          TERMINAL_FONT_MIN,
          Math.min(TERMINAL_FONT_MAX, Number(body.size)),
        );
        return this.pushed();
      case "/api/clipboard":
        return this.clipboardRoute(request.body);
      case "/api/demo/sample_hub":
        return this.sampleHub();
      case "/api/font":
        return { code: "font_absent" };
      case "/api/fs":
        return { path: "/", dirs: ["remote"] };
      case "/api/open_link":
        window.open(textField(body, "url"), "_blank", "noopener");
        return {};
      default:
        return {};
    }
  }

  private state(): unknown {
    const client = this.hub.clientRow(this.clientId);
    const list = this.hub.serviceList(this.language);
    const isVisible = this.isJoined && client !== null;
    const isOverlayAllowed = this.hub.isAllowed(
      this.clientId,
      "overlay",
      "",
      "",
    );
    const networks = isOverlayAllowed
      ? this.hub.publishedOverlays().map((provider) => ({ provider }))
      : [];
    const apps = isVisible
      ? list.apps.filter((app) =>
          app.entries.some((entry) =>
            this.hub.isAllowed(
              this.clientId,
              entry.type,
              app.device_id,
              app.id,
            ),
          ),
        )
      : [];
    const appEntries = apps.flatMap((app) =>
      app.entries.map((entry) => {
        const run = this.runs.get(app.id);
        const port = run?.ports[entry.name] ?? entry.local_port;
        return {
          hub_id: DEMO_HUB_ID,
          id: entry.id,
          app_id: app.id,
          name: entry.name,
          type: entry.type,
          title: app.title,
          device_id: app.device_id,
          device_name: app.device_name,
          payload: entry.payload,
          is_healthy: entry.is_healthy,
          local_port: port,
          forward: run?.isInUse === true ? port : 0,
          job: "",
          last_error: null,
        };
      }),
    );
    const others = isVisible
      ? list.services
          .filter((service) =>
            this.hub.isAllowed(
              this.clientId,
              service.type,
              service.device_id,
              service.id,
            ),
          )
          .map((service) => ({
            hub_id: DEMO_HUB_ID,
            id: service.id,
            app_id: "",
            name: service.title,
            type: service.type,
            title: service.title,
            device_id: service.device_id,
            device_name: service.device_name,
            module: service.description_code,
            description_code: service.description_code,
            description_params: service.description_params,
            payload: service.payload,
            is_healthy: service.is_healthy,
            local_port: "auto",
            forward: 0,
            job: this.desktopJobs.get(service.id) ?? "",
            last_error: null,
            mount_default: `~/remote/${service.device_name}-${service.title}`,
          }))
      : [];
    return {
      version: DEMO_HUB_VERSION,
      carried_versions: {},
      language: this.language,
      theme: this.theme,
      terminal_font_size: this.terminalFontSize,
      hostname:
        this.machine.name || (client?.name ?? sample("我的手机", "My phone")),
      platform: { os: this.machine.os, arch: this.machine.arch },
      mount_location_shape: "path",
      mount_location_suggestion: "~/remote",
      mount_location_choices: [],
      home: "~",
      is_ssh_include_enabled: this.isSshIncludeEnabled,
      is_overlay_routes_wanted: this.isOverlayRoutesWanted,
      overlay_routes: this.overlayRoutes(),
      ssh_machines: isVisible ? this.sshMachines(apps) : [],
      ssh_jump_hosts: this.jumpHosts,
      ssh_forwards: this.forwards,
      notices: [],
      viewers: Object.fromEntries(
        [...this.openViewers].map((key) => [key, { is_running: true }]),
      ),
      ai: {},
      ai_tool_configs: Object.fromEntries(
        CODING_AGENT_TOOLS.map((tool) => [
          tool,
          { is_enabled: AI_TOOLS_ON.includes(tool) },
        ]),
      ),
      client_update: {
        version: this.updateVersion,
        job: this.updateJob,
        checked_at: this.updateCheckedAt,
        download: this.updateDownload,
        last_error: null,
      },
      hubs: [
        ...(this.isJoined ? [this.hubRow(client !== null, networks)] : []),
        ...(this.isOfficeJoined ? [this.officeHubRow()] : []),
        ...(this.isLabJoined ? [this.labHubRow()] : []),
      ],
      apps: [
        ...this.labApps(),
        ...apps.map((app) => {
          const run = this.runs.get(app.id);
          return {
            hub_id: DEMO_HUB_ID,
            id: app.id,
            title: app.title,
            source: app.source,
            device_id: app.device_id,
            device_name: app.device_name,
            local_name: app.local_name,
            job: run?.job ?? "",
            last_error: null,
            is_in_use: run?.isInUse ?? false,
          };
        }),
      ],
      services: [...appEntries, ...others, ...this.labEntries()],
      mounts: this.mounts,
      terminals: {
        machines: this.machines(),
        sessions: this.sessions(),
      },
    };
  }

  private word(key: DemoWordKey): string {
    return demoWord(this.language, key);
  }

  private notify(key: DemoWordKey): void {
    this.hub.notify(this.word(key));
  }

  private machines(): {
    hub_id: string;
    device_id: string;
    name: string;
    is_online: boolean;
    accounts: string[];
    hostname: string;
    platform_os: string;
    address: string;
    metrics_seed: number;
  }[] {
    const own =
      this.isJoined && this.hub.clientRow(this.clientId) !== null
        ? this.hub
            .terminalMachines(this.clientId)
            .map((machine) => ({ ...machine, hub_id: DEMO_HUB_ID }))
        : [];
    const lab = this.isLabJoined
      ? [
          {
            hub_id: DEMO_LAB_HUB_ID,
            device_id: DEMO_LAB_DEVICE_ID,
            name: this.word("lab_machine_name"),
            is_online: true,
            accounts: [DEMO_ACCOUNT],
            hostname: DEMO_LAB_DEVICE_HOSTNAME,
            platform_os: "linux",
            address: DEMO_LAB_HUB_ADDRESS,
            metrics_seed: DEMO_LAB_METRICS_SEED,
          },
        ]
      : [];
    return [...own, ...lab];
  }

  private sessions(): Record<string, unknown>[] {
    const owner = this.hub.clientRow(this.clientId);
    return [...this.terminals.values()]
      .filter((terminal) => !terminal.isViewer)
      .map((terminal) => ({
        hub_id: terminal.hubId,
        session_id: terminal.sessionId,
        device_id: terminal.deviceId,
        owner: this.clientId,
        owner_name: owner?.name ?? "",
        is_owned: true,
        is_persistent: terminal.isPersistent,
        is_shared: terminal.isShared,
        attached_count: 1,
        title: terminal.title,
      }));
  }

  private labApps(): Record<string, unknown>[] {
    if (!this.isLabJoined) {
      return [];
    }
    const run = this.runs.get(DEMO_LAB_APP_ID);
    return [
      {
        hub_id: DEMO_LAB_HUB_ID,
        id: DEMO_LAB_APP_ID,
        title: DEMO_LAB_APP_TITLE,
        source: "module",
        device_id: DEMO_LAB_DEVICE_ID,
        device_name: this.word("lab_machine_name"),
        local_name: `gitea.${DEMO_LAB_DEVICE_HOSTNAME}.localhost`,
        job: run?.job ?? "",
        last_error: null,
        is_in_use: run?.isInUse ?? false,
      },
    ];
  }

  private labEntries(): Record<string, unknown>[] {
    if (!this.isLabJoined) {
      return [];
    }
    const run = this.runs.get(DEMO_LAB_APP_ID);
    const port = run?.ports.web ?? DEMO_LAB_APP_PORT;
    return [
      {
        hub_id: DEMO_LAB_HUB_ID,
        id: `${DEMO_LAB_APP_ID}_web`,
        app_id: DEMO_LAB_APP_ID,
        name: "web",
        type: "web",
        title: DEMO_LAB_APP_TITLE,
        device_id: DEMO_LAB_DEVICE_ID,
        device_name: this.word("lab_machine_name"),
        payload: {
          url: `http://${DEMO_LAB_HUB_ADDRESS}:${DEMO_LAB_APP_PORT}/`,
          is_token_required: false,
        },
        is_healthy: true,
        local_port: port,
        forward: run?.isInUse === true ? port : 0,
        job: "",
        last_error: null,
      },
    ];
  }

  private labHubRow(): Record<string, unknown> {
    const connection = this.isLabConnected ? "connected" : "connecting";
    const record = this.record(DEMO_LAB_HUB_ID);
    return {
      hub_id: DEMO_LAB_HUB_ID,
      binding_id: DEMO_LAB_HUB_ID,
      hub_name: this.word("lab_hub_name"),
      gateway_url: `https://${DEMO_LAB_HUB_ADDRESS}:${DEMO_AGENT_PORT}`,
      software: `neutrino_hub ${DEMO_HUB_VERSION}`,
      hub_os: "linux",
      connection,
      wait_reason: "",
      reached_through: "direct",
      rtt_ms: this.isLabConnected ? this.lastRtt(record) : null,
      connected_at: this.isLabConnected ? this.labConnectedAt : null,
      last_connected_at: null,
      session_up_bytes: 0,
      session_down_bytes: 0,
      is_panel_allowed: false,
      panel_forward: "",
      last_error: null,
      is_exit: false,
      overlay: {
        network: "",
        networks: [],
        state: "off",
        stage: "",
        address: "",
        error: null,
        is_auto_connect: false,
      },
      ...this.detailFields(DEMO_LAB_HUB_ID, this.isLabConnected),
      jobs: {
        is_refreshing: this.isRefreshing,
        overlay_job: "",
        is_leaving: this.isLabLeaving,
        is_opening_panel: false,
        is_testing: record.testRun !== null,
      },
    };
  }

  /** The hub out of reach: its rounds fail, and it waits between them. */
  private officeHubRow(): Record<string, unknown> {
    const record = this.record(DEMO_OFFICE_HUB_ID);
    return {
      hub_id: DEMO_OFFICE_HUB_ID,
      binding_id: DEMO_OFFICE_HUB_ID,
      hub_name: this.word("office_hub_name"),
      gateway_url: `https://${DEMO_OFFICE_HOST}:${DEMO_AGENT_PORT}`,
      software: `neutrino_hub ${DEMO_HUB_VERSION}`,
      hub_os: "linux",
      connection: this.isOfficeDialling ? "connecting" : "waiting",
      wait_reason: this.isOverlayUp(DEMO_OFFICE_HUB_ID, "easytier")
        ? "hub_off_overlay"
        : "hub_silent",
      next_round_at: this.isOfficeDialling ? null : this.officeNextRoundAt,
      reached_through: "sakurafrp",
      rtt_ms: null,
      connected_at: null,
      last_connected_at:
        this.homeConnectedAt + HOME_SESSION_S - OFFICE_LAST_CONNECTED_S,
      session_up_bytes: 0,
      session_down_bytes: 0,
      is_panel_allowed: true,
      panel_forward: "",
      last_error: null,
      is_exit: false,
      overlay: this.overlayOf(DEMO_OFFICE_HUB_ID, [{ provider: "easytier" }]),
      ...this.detailFields(DEMO_OFFICE_HUB_ID, false),
      jobs: {
        is_refreshing: this.isRefreshing,
        overlay_job: this.overlayJob(DEMO_OFFICE_HUB_ID),
        is_leaving: this.isOfficeLeaving,
        is_opening_panel: false,
        is_testing: record.testRun !== null,
      },
    };
  }

  private hubRow(
    isKnown: boolean,
    networks: { provider: string }[],
  ): Record<string, unknown> {
    const client = this.hub.clientRow(this.clientId);
    const isDisabled = client?.is_disabled ?? false;
    const connection = !isKnown
      ? "waiting"
      : isDisabled
        ? "disabled"
        : "connected";
    const record = this.record(DEMO_HUB_ID);
    const isConnected = connection === "connected";
    return {
      hub_id: DEMO_HUB_ID,
      binding_id: DEMO_HUB_ID,
      hub_name: this.hub.hubName(),
      gateway_url: `https://${DEMO_HUB_ADDRESS}:${DEMO_AGENT_PORT}`,
      software: `neutrino_hub ${DEMO_HUB_VERSION}`,
      hub_os: "linux",
      connection,
      wait_reason: isKnown ? "" : "unknown_device",
      reached_through: record.winner,
      rtt_ms: isConnected ? this.lastRtt(record) : null,
      connected_at: isConnected ? this.homeConnectedAt : null,
      last_connected_at: isConnected ? null : nowSeconds(),
      session_up_bytes: isConnected ? this.sessionUpBytes : 0,
      session_down_bytes: isConnected ? this.sessionDownBytes : 0,
      is_panel_allowed:
        isKnown && this.hub.isAllowed(this.clientId, "panel", "", ""),
      panel_forward: "",
      last_error: null,
      is_exit: this.isExit,
      overlay: this.overlayOf(DEMO_HUB_ID, networks),
      ...this.detailFields(DEMO_HUB_ID, isConnected),
      usage_today: {
        features: this.usageFeatures,
        apps: this.usageApps,
        paths: this.usagePaths,
      },
      jobs: {
        is_refreshing: this.isRefreshing,
        overlay_job: this.overlayJob(DEMO_HUB_ID),
        is_leaving: this.isLeaving,
        is_opening_panel: false,
        is_testing: record.testRun !== null,
      },
    };
  }

  // --- a hub's paths, rounds, heartbeats and tests, for Details ---

  private record(hubId: string): DemoHubRecord {
    const held = this.records.get(hubId);
    if (held !== undefined) {
      return held;
    }
    const made: DemoHubRecord = {
      offPaths: new Set(),
      results: new Map(),
      winner: "",
      lastRoundAt: null,
      beats: [],
      test: null,
      testRun: null,
    };
    this.records.set(hubId, made);
    return made;
  }

  /** The fields of a hub's entry the Details page and Configure read. */
  private detailFields(
    hubId: string,
    isConnected: boolean,
  ): Record<string, unknown> {
    const record = this.record(hubId);
    const run = record.testRun;
    return {
      paths: this.pathsOf(hubId).map((base) => {
        const result = record.results.get(base.path);
        return {
          path: base.path,
          address: base.address,
          node: base.node,
          link: this.linkOf(hubId, base.path),
          ip_version: base.ipVersion,
          is_enabled: !record.offPaths.has(base.path),
          result: result?.result ?? "",
          handshake_ms: result?.handshake_ms ?? null,
        };
      }),
      last_round_at: record.lastRoundAt,
      rtt_history: isConnected ? record.beats : [],
      usage_today: { features: {}, apps: [], paths: {} },
      test: record.test,
      test_run:
        run === null
          ? null
          : {
              traffic_mb: run.traffic_mb,
              started_at: run.started_at,
              is_reach_only: run.is_reach_only,
              paths: run.paths,
            },
    };
  }

  /** The paths a hub has, in the rank order of a round. */
  private pathsOf(hubId: string): DemoPathBase[] {
    if (hubId === DEMO_LAB_HUB_ID) {
      return [
        this.base("direct", `${DEMO_LAB_HUB_ADDRESS}:${DEMO_AGENT_PORT}`),
      ];
    }
    if (hubId === DEMO_OFFICE_HUB_ID) {
      return [
        {
          ...this.base("direct", `${DEMO_OFFICE_HOST}:${DEMO_AGENT_PORT}`),
          failure: "no_answer",
        },
        {
          ...this.base(
            "easytier",
            `${DEMO_OFFICE_EASYTIER_ADDRESS}:${DEMO_AGENT_PORT}`,
          ),
          failure: "no_answer",
        },
        {
          ...this.base("sakurafrp", DEMO_OFFICE_FRP_ADDRESS),
          node: this.word("office_node_name"),
          failure: "refused",
        },
      ];
    }
    const paths = [this.base("lan", `${DEMO_HUB_ADDRESS}:${DEMO_AGENT_PORT}`)];
    if (this.hub.isWayOn("direct")) {
      paths.push(this.base("direct", `${DEMO_WAN_ADDRESS}:${DEMO_AGENT_PORT}`));
    }
    if (this.hub.isWayOn("ddns")) {
      paths.push(this.base("ddns", hostPort(DEMO_DDNS.url)));
    }
    for (const provider of this.hub.publishedOverlays()) {
      const address = OVERLAY_HUB_ADDRESSES[provider] ?? "";
      paths.push(this.base(provider, `${address}:${DEMO_AGENT_PORT}`));
    }
    if (this.hub.isWayOn("frps")) {
      paths.push(this.base("frps", hostPort(DEMO_FRPS.url)));
    }
    if (this.hub.isWayOn("sakurafrp")) {
      paths.push({
        ...this.base("sakurafrp", hostPort(DEMO_SAKURAFRP.url)),
        node: DEMO_SAKURAFRP.node_name,
      });
    }
    if (this.hub.isWayOn("openfrp")) {
      paths.push({
        ...this.base("openfrp", hostPort(DEMO_OPENFRP.url)),
        node: DEMO_OPENFRP.node_name,
      });
    }
    if (this.hub.isWayOn("chmlfrp")) {
      paths.push({
        ...this.base("chmlfrp", hostPort(DEMO_CHMLFRP.url)),
        node: DEMO_CHMLFRP.node_name,
      });
    }
    if (this.hub.isWayOn("cloudflare")) {
      paths.push(
        this.base("cloudflare", `${hostPort(DEMO_CLOUDFLARE.url)}:443`),
      );
    }
    if (this.hub.isWayOn("relay")) {
      paths.push(this.base("ssh_relay", hostPort(DEMO_RELAY.url)));
    }
    return paths;
  }

  private base(path: string, address: string): DemoPathBase {
    const isIp = path === "lan" || path === "direct";
    return {
      path,
      address,
      node: "",
      ipVersion: isIp ? (address.startsWith("[") ? 6 : 4) : 0,
      failure: "",
    };
  }

  /** A virtual network's link to the hub's peer, while this client is on it. */
  private linkOf(hubId: string, path: string): string {
    return OVERLAY_PATHS.has(path) && this.isOverlayUp(hubId, path)
      ? "p2p"
      : "";
  }

  private isOverlayUp(hubId: string, path: string): boolean {
    return (
      this.overlay.hubId === hubId &&
      this.overlay.state === "on" &&
      this.engineOf(hubId) === path
    );
  }

  /** The engine a hub's network runs on: the office hub publishes one. */
  private engineOf(hubId: string): string {
    return hubId === DEMO_OFFICE_HUB_ID ? "easytier" : this.overlay.network;
  }

  /** A hub's virtual network, off unless the machine's network is its. */
  private overlayOf(
    hubId: string,
    networks: { provider: string }[],
  ): Record<string, unknown> {
    const isOwn = this.overlay.hubId === hubId;
    return {
      network: this.engineOf(hubId),
      networks,
      state: isOwn ? this.overlay.state : "off",
      stage: isOwn && this.overlay.job === "connecting" ? "login" : "",
      address: isOwn ? this.overlay.address : "",
      error: null,
      is_auto_connect: this.autoConnectHubId === hubId,
    };
  }

  /** What the routes switch gives on the network this machine is on, or
   * null while the switch is off or no network is on. */
  private overlayRoutes(): OverlayRoutesView | null {
    if (!this.isOverlayRoutesWanted || this.overlay.state !== "on") {
      return null;
    }
    const offered =
      this.overlay.hubId === DEMO_OFFICE_HUB_ID
        ? OFFICE_OFFERED_ROUTES
        : HOME_OFFERED_ROUTES;
    return routesView(true, offered, [
      {
        network: CLIENT_WIFI_NETWORK,
        name: CLIENT_WIFI_NAMES[this.machine.os] ?? CLIENT_WIFI_NAME_DEFAULT,
      },
    ]);
  }

  private overlayJob(hubId: string): string {
    return this.overlay.hubId === hubId ? this.overlay.job : "";
  }

  /** Runs a round on the home hub once the ways in it gives move, as a
   * state whose addresses change starts one. */
  private roundOnNewPaths(): void {
    const paths = this.pathsOf(DEMO_HUB_ID)
      .map((base) => base.path)
      .join();
    if (this.homePaths !== "" && paths !== this.homePaths) {
      this.runRound(DEMO_HUB_ID);
    }
    this.homePaths = paths;
  }

  /**
   * Runs one round: every path switched on is dialled, and the best one whose
   * handshake completes carries the channel.
   */
  private runRound(hubId: string): void {
    const record = this.record(hubId);
    record.results.clear();
    let best: DemoPathBase | null = null;
    const completed: DemoPathBase[] = [];
    for (const base of this.pathsOf(hubId)) {
      if (record.offPaths.has(base.path)) {
        record.results.set(base.path, {
          result: "switched_off",
          handshake_ms: null,
        });
      } else if (
        OVERLAY_PATHS.has(base.path) &&
        !this.isOverlayUp(hubId, base.path)
      ) {
        record.results.set(base.path, {
          result: "no_answer",
          handshake_ms: null,
        });
      } else if (base.failure !== "") {
        record.results.set(base.path, {
          result: base.failure,
          handshake_ms: null,
        });
      } else {
        completed.push(base);
        if (
          best === null ||
          (PATH_RANKS[base.path] ?? 9) < (PATH_RANKS[best.path] ?? 9)
        ) {
          best = base;
        }
      }
    }
    for (const base of completed) {
      record.results.set(base.path, {
        result: base === best ? "won" : "closed",
        handshake_ms: PATH_SAMPLES[base.path]?.[0] ?? null,
      });
    }
    if (best !== null && best.path !== record.winner) {
      record.winner = best.path;
      record.beats = heartbeats(this.pathRtt(best.path));
    }
    record.lastRoundAt = nowSeconds();
  }

  private pathRtt(path: string): number {
    return PATH_SAMPLES[path]?.[1] ?? 1;
  }

  private lastRtt(record: DemoHubRecord): number | null {
    for (let index = record.beats.length - 1; index >= 0; index -= 1) {
      const rtt = record.beats[index]?.rtt_ms;
      if (typeof rtt === "number") {
        return rtt;
      }
    }
    return null;
  }

  /** The home hub as the page opens: its round, its heartbeats, its test. */
  private startHome(): void {
    const record = this.record(DEMO_HUB_ID);
    this.runRound(DEMO_HUB_ID);
    record.lastRoundAt = this.homeConnectedAt;
    const finishedAt = nowSeconds() - HOME_TEST_AGO_S;
    record.test = {
      traffic_mb: TEST_TRAFFIC_MB,
      round_trip_timeout_ms: ROUND_TRIP_TIMEOUT_MS,
      started_at: finishedAt - HOME_TEST_TOOK_S,
      finished_at: finishedAt,
      is_reach_only: false,
      paths: this.pathsOf(DEMO_HUB_ID).map((base) =>
        OVERLAY_PATHS.has(base.path) &&
        !this.isOverlayUp(DEMO_HUB_ID, base.path)
          ? { path: base.path, result: "no_answer", handshake_ms: null }
          : {
              path: base.path,
              result: "closed",
              ...testNumbers(base.path, false),
            },
      ),
    };
    this.runRound(DEMO_OFFICE_HUB_ID);
  }

  /** One heartbeat of every connected hub, and the bytes the session moved. */
  private heartbeat(): void {
    const now = nowSeconds();
    for (const [hubId, isConnected] of [
      [DEMO_HUB_ID, this.isJoined],
      [DEMO_LAB_HUB_ID, this.isLabConnected],
    ] as const) {
      const record = this.record(hubId);
      if (!isConnected || record.winner === "") {
        continue;
      }
      const beat = Math.floor(now / (HEARTBEAT_MS / 1000));
      const shape = HEARTBEAT_SHAPE[beat % HEARTBEAT_SHAPE.length] ?? null;
      record.beats.push({
        at: now,
        rtt_ms:
          shape === null
            ? null
            : Math.round(this.pathRtt(record.winner) * shape * 10) / 10,
      });
      record.beats.splice(
        0,
        Math.max(0, record.beats.length - HEARTBEATS_KEPT),
      );
    }
    if (this.isJoined) {
      this.sessionUpBytes += HEARTBEAT_UP_BYTES;
      this.sessionDownBytes += HEARTBEAT_DOWN_BYTES;
      const moved = HEARTBEAT_UP_BYTES + HEARTBEAT_DOWN_BYTES;
      this.usageFeatures.apps = (this.usageFeatures.apps ?? 0) + moved;
      const busiest = this.usageApps[0];
      if (busiest !== undefined) {
        busiest.bytes += moved;
      }
      const path = this.record(DEMO_HUB_ID).winner;
      this.usagePaths[path] = (this.usagePaths[path] ?? 0) + moved;
    }
    this.push();
  }

  private waitForOfficeRound(): void {
    this.officeNextRoundAt = nowSeconds() + OFFICE_WAIT_S;
    window.setTimeout(() => {
      if (!this.isOfficeJoined) {
        return;
      }
      this.isOfficeDialling = true;
      this.push();
      window.setTimeout(() => {
        this.isOfficeDialling = false;
        this.runRound(DEMO_OFFICE_HUB_ID);
        this.waitForOfficeRound();
        this.push();
      }, OFFICE_ROUND_MS);
    }, OFFICE_WAIT_S * 1000);
  }

  /**
   * Configure's Save of the switches: the paths a round dials and the hub
   * that connects at start. A change of paths starts a round.
   */
  private configureHub(body: Record<string, unknown>): unknown {
    const hubId = textField(body, "hub_id");
    const record = this.record(hubId);
    const paths = (body.paths ?? {}) as Record<string, boolean>;
    const offPaths = new Set(
      Object.entries(paths)
        .filter(([, isOn]) => !isOn)
        .map(([path]) => path),
    );
    if (offPaths.size >= this.pathsOf(hubId).length) {
      return { code: "path_last", params: {} };
    }
    const isPathsChanged =
      [...offPaths].sort().join() !== [...record.offPaths].sort().join();
    record.offPaths = offPaths;
    if (body.is_auto_connect === true) {
      this.autoConnectHubId = hubId;
    } else if (this.autoConnectHubId === hubId) {
      this.autoConnectHubId = "";
    }
    if (isPathsChanged) {
      this.runRound(hubId);
    }
    return this.pushed();
  }

  /**
   * Starts a test: each path in turn, every step of it on a connected hub and
   * the handshake alone on one out of reach.
   */
  private startTest(hubId: string, trafficMb: number): unknown {
    const record = this.record(hubId);
    if (record.testRun !== null) {
      return this.state();
    }
    const isReachOnly = hubId === DEMO_OFFICE_HUB_ID;
    const paths = this.pathsOf(hubId).filter(
      (base) => !record.offPaths.has(base.path),
    );
    const run: DemoTestRun = {
      traffic_mb: trafficMb,
      started_at: nowSeconds(),
      is_reach_only: isReachOnly,
      paths: paths.map((base) => ({
        path: base.path,
        stage: "waiting",
        progress: 0,
      })),
      done: [],
      timer: 0,
    };
    record.testRun = run;
    run.timer = window.setInterval(
      () => this.stepTest(hubId, run, paths),
      TEST_TICK_MS,
    );
    return this.pushed();
  }

  private stepTest(
    hubId: string,
    run: DemoTestRun,
    paths: DemoPathBase[],
  ): void {
    const index = run.paths.findIndex((path) => path.stage !== "done");
    const step = run.paths[index];
    const base = paths[index];
    if (step === undefined || base === undefined) {
      this.endTest(hubId, run);
      return;
    }
    const failure =
      OVERLAY_PATHS.has(base.path) && !this.isOverlayUp(hubId, base.path)
        ? "no_answer"
        : base.failure;
    const length = run.is_reach_only ? TEST_REACH_PATH_MS : TEST_PATH_MS;
    step.progress = Math.min(1, step.progress + TEST_TICK_MS / length);
    if (failure !== "" || step.progress >= 1) {
      step.stage = "done";
      step.progress = 1;
      run.done.push(
        failure !== ""
          ? { path: base.path, result: failure, handshake_ms: null }
          : run.is_reach_only
            ? {
                path: base.path,
                result: "closed",
                handshake_ms: strayed(PATH_SAMPLES[base.path]?.[0] ?? 50),
              }
            : {
                path: base.path,
                result: "closed",
                ...testNumbers(base.path, true),
              },
      );
    } else if (run.is_reach_only || step.progress < 0.1) {
      step.stage = "handshake";
    } else if (step.progress < 0.4) {
      step.stage = "idle";
    } else if (step.progress < 0.7) {
      step.stage = "download";
    } else {
      step.stage = "upload";
    }
    this.push();
  }

  private endTest(hubId: string, run: DemoTestRun): void {
    window.clearInterval(run.timer);
    const record = this.record(hubId);
    record.testRun = null;
    record.test = {
      traffic_mb: run.traffic_mb,
      round_trip_timeout_ms: ROUND_TRIP_TIMEOUT_MS,
      started_at: run.started_at,
      finished_at: nowSeconds(),
      is_reach_only: run.is_reach_only,
      paths: run.done,
    };
    this.push();
  }

  /**
   * Saves the last test's report as a file: the paths' kinds and numbers,
   * the versions and systems, the day, and nothing that names a place.
   */
  private exportTest(hubId: string): unknown {
    const test = this.record(hubId).test;
    if (test === null) {
      return {};
    }
    const date = reportDate(test.finished_at);
    const report = {
      format: REPORT_FORMAT,
      date,
      client: {
        version: DEMO_HUB_VERSION,
        os: this.machine.os,
        arch: this.machine.arch,
      },
      hub: { version: DEMO_HUB_VERSION, os: "linux" },
      test: {
        traffic_mb: test.traffic_mb,
        round_trip_timeout_ms: test.round_trip_timeout_ms,
        idle_round_trips: REPORT_IDLE_ROUND_TRIPS,
        load_seconds: REPORT_LOAD_SECONDS,
        is_reach_only: test.is_reach_only,
      },
      paths: test.paths.map((tested) => {
        const base = this.pathsOf(hubId).find(
          (each) => each.path === tested.path,
        );
        const kind: Record<string, unknown> = { path: tested.path };
        const provider = FRP_PROVIDERS[tested.path];
        if (provider !== undefined) {
          kind.provider = provider;
          kind.node = base?.node ?? "";
        }
        if (OVERLAY_PATHS.has(tested.path) && tested.result === "closed") {
          kind.link = "p2p";
        }
        if (base !== undefined && base.ipVersion !== 0) {
          kind.ip_version = base.ipVersion;
        }
        return { ...kind, ...tested };
      }),
    };
    const file = new Blob([JSON.stringify(report, null, 2)], {
      type: "application/json",
    });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = `neutrino-path-test-${date}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(link.href), JOB_MS);
    return {};
  }

  /** Check for updates: the release sites name a newer client. */
  private checkClient(): unknown {
    this.updateJob = "checking";
    window.setTimeout(() => {
      this.updateJob = "";
      this.updateVersion = CLIENT_UPDATE_VERSION;
      this.updateCheckedAt = nowSeconds();
      this.push();
    }, CLIENT_CHECK_MS);
    return this.pushed();
  }

  /** Opens the client on a running update of its own. */
  showClientUpdate(): void {
    this.startPage = "settings";
    this.updateVersion = CLIENT_UPDATE_VERSION;
    this.updateCheckedAt = nowSeconds();
    this.updateClient();
  }

  /** Update: the package downloads, and the demo installs nothing. */
  private updateClient(): unknown {
    const startedAt = performance.now();
    const isStalling = DEMO_UPDATE_SAMPLE === "client_stalled";
    const tell = () => {
      const elapsedMs = performance.now() - startedAt;
      const arrivedMs = isStalling
        ? Math.min(elapsedMs, CLIENT_STALL_AFTER_MS)
        : elapsedMs;
      const received = Math.round((arrivedMs / 1000) * CLIENT_PACKAGE_SPEED);
      if (received >= CLIENT_PACKAGE_BYTES) {
        this.installClient();
        return;
      }
      const isStalled = elapsedMs - arrivedMs >= CLIENT_STALL_SEEN_MS;
      this.updateDownload = {
        site: this.hub.isProxyCarried() ? "github.com" : "cnb.cool",
        received_bytes: received,
        total_bytes: CLIENT_PACKAGE_BYTES,
        speed_bytes: isStalled ? 0 : CLIENT_PACKAGE_SPEED,
      };
      this.push();
    };
    this.updateJob = "updating";
    window.clearInterval(this.updateTimer);
    this.updateTimer = window.setInterval(tell, CLIENT_DOWNLOAD_TICK_MS);
    tell();
    return this.pushed();
  }

  /** The package is here: its installer runs, then the demo says it is one. */
  private installClient(): void {
    window.clearInterval(this.updateTimer);
    this.updateDownload = null;
    this.push();
    window.setTimeout(() => {
      this.updateJob = "";
      this.notify("refusal");
      this.push();
    }, CLIENT_INSTALL_MS);
  }

  /** Cancel: the download ends and its bytes go. */
  private stopClientUpdate(): unknown {
    window.clearInterval(this.updateTimer);
    this.updateDownload = null;
    this.updateJob = "";
    return this.pushed();
  }

  private push(): void {
    const state = this.state();
    for (const listener of this.listeners) {
      listener(state);
    }
  }

  private pushed(): unknown {
    this.push();
    return this.state();
  }

  /** The sample machine, then each machine whose SSH server the hub lists. */
  private sshMachines(apps: AppView[]): DemoSshMachine[] {
    const machines = apps
      .filter((app) => app.id.startsWith(SSH_APP_PREFIX))
      .map((app) => {
        const entries = app.entries.filter((entry) => entry.type === "ssh");
        const host = app.local_name.split(".")[1] ?? app.device_id;
        return {
          hub_id: DEMO_HUB_ID,
          device_id: app.device_id,
          name: app.device_name,
          host,
          is_healthy: entries.every((entry) => entry.is_healthy !== false),
          accounts: entries.map((entry) => ({
            account: entry.payload.account ?? "",
            local_port: entry.local_port,
            key_file: sshKeyFile(host, entry.payload.account ?? ""),
          })),
        };
      });
    return [DEMO_SSH_VIA, ...machines];
  }

  /** Adds a jump host, or replaces the one `original` names. */
  private setJumpHost(body: Record<string, unknown>): unknown {
    const jump: DemoJumpHost = {
      name: textField(body, "name"),
      host: textField(body, "host"),
      port: Number(body.port) || SSH_PORT,
      account: textField(body, "account"),
      key_file: textField(body, "key_file"),
      via_hub_id: textField(body, "via_hub_id"),
      via_device_id: textField(body, "via_device_id"),
    };
    const at = this.jumpHosts.findIndex(
      (held) => held.name === textField(body, "original"),
    );
    if (at >= 0) {
      this.jumpHosts[at] = jump;
    } else {
      this.jumpHosts.push(jump);
    }
    return this.pushed();
  }

  private removeJumpHost(name: string): unknown {
    const at = this.jumpHosts.findIndex((held) => held.name === name);
    if (at >= 0) {
      this.jumpHosts.splice(at, 1);
    }
    return this.pushed();
  }

  /** Adds a forward, stopped, or replaces the one `original` names. */
  private setForward(body: Record<string, unknown>): unknown {
    const at = this.forwards.findIndex(
      (held) => held.name === textField(body, "original"),
    );
    const held = this.forwards[at];
    const forward: DemoSshForward = {
      name: textField(body, "name"),
      local_port: Number(body.local_port),
      target_host: textField(body, "target_host"),
      target_port: Number(body.target_port),
      via_kind: textField(body, "via_kind") === "jump" ? "jump" : "machine",
      via_hub_id: textField(body, "via_hub_id"),
      via_device_id: textField(body, "via_device_id"),
      via_account: textField(body, "via_account"),
      via_jump: textField(body, "via_jump"),
      is_autostart: body.is_autostart === true,
      state: "stopped",
      code: "",
      params: {},
    };
    if (held === undefined) {
      this.forwards.push(forward);
      return this.pushed();
    }
    this.forwards[at] = forward;
    if (held.state !== "stopped") {
      this.startForward(forward);
    }
    return this.pushed();
  }

  private removeForward(name: string): unknown {
    const at = this.forwards.findIndex((held) => held.name === name);
    if (at >= 0) {
      this.forwards.splice(at, 1);
    }
    return this.pushed();
  }

  /** Start or Stop: a port another program holds fails the forward. */
  private runForward(name: string, isStart: boolean): unknown {
    const forward = this.forwards.find((held) => held.name === name);
    if (forward === undefined) {
      return this.state();
    }
    if (isStart) {
      this.startForward(forward);
    } else {
      forward.state = "stopped";
      forward.code = "";
    }
    return this.pushed();
  }

  private startForward(forward: DemoSshForward): void {
    const isBusy = DEMO_BUSY_PORTS.includes(forward.local_port);
    forward.state = isBusy ? "failing" : "running";
    forward.code = isBusy ? FORWARD_PORT_IN_USE : "";
  }

  private run(appId: string): DemoAppRun {
    const held = this.runs.get(appId);
    if (held !== undefined) {
      return held;
    }
    const made: DemoAppRun = { job: "", isInUse: false, ports: {} };
    this.runs.set(appId, made);
    return made;
  }

  /** Drops the running state of an app the hub no longer publishes. */
  private dropGoneApps(): void {
    const published = new Set(this.hub.serviceList().apps.map((app) => app.id));
    published.add(DEMO_LAB_APP_ID);
    for (const appId of this.runs.keys()) {
      if (!published.has(appId)) {
        this.runs.delete(appId);
      }
    }
    this.noteAppsInUse();
  }

  private noteAppsInUse(): void {
    let count = 0;
    for (const run of this.runs.values()) {
      if (run.isInUse) {
        count += 1;
      }
    }
    this.hub.setAppsInUse(count);
  }

  private refresh(): unknown {
    this.isRefreshing = true;
    window.setTimeout(() => {
      this.isRefreshing = false;
      this.push();
    }, JOB_MS);
    return this.pushed();
  }

  private useApp(appId: string): unknown {
    const run = this.run(appId);
    run.job = "opening";
    window.setTimeout(() => {
      run.job = "";
      run.isInUse = true;
      this.noteAppsInUse();
      this.push();
    }, JOB_MS);
    return this.pushed();
  }

  private stopApp(appId: string): unknown {
    const run = this.run(appId);
    run.job = "disconnecting";
    window.setTimeout(() => {
      run.job = "";
      run.isInUse = false;
      this.noteAppsInUse();
      this.push();
    }, JOB_MS);
    return this.pushed();
  }

  private openApp(appId: string): unknown {
    const run = this.run(appId);
    run.job = "opening";
    window.setTimeout(() => {
      run.job = "";
      this.notify("open_notice");
      this.push();
    }, JOB_MS);
    return this.pushed();
  }

  private setPorts(body: Record<string, unknown>): unknown {
    const run = this.run(textField(body, "app_id"));
    const ports = (body.ports ?? {}) as Record<string, number | null>;
    for (const [name, port] of Object.entries(ports)) {
      if (port === null) {
        delete run.ports[name];
      } else {
        run.ports[name] = port;
      }
    }
    return this.pushed();
  }

  private leave(hubId: string): unknown {
    if (hubId === DEMO_LAB_HUB_ID) {
      return this.leaveLab();
    }
    if (hubId === DEMO_OFFICE_HUB_ID) {
      return this.leaveOffice();
    }
    this.isLeaving = true;
    window.setTimeout(() => {
      this.isLeaving = false;
      this.isJoined = false;
      this.endTerminalsOf(DEMO_HUB_ID);
      this.closeViewersOf(DEMO_HUB_ID);
      for (const appId of this.runs.keys()) {
        if (appId !== DEMO_LAB_APP_ID) {
          this.runs.delete(appId);
        }
      }
      this.mounts.length = 0;
      if (this.overlay.hubId === DEMO_HUB_ID) {
        if (this.overlay.state === "on") {
          this.hub.noteOverlayClient(this.overlay.network, -1);
        }
        this.overlay.state = "off";
        this.overlay.address = "";
        this.overlay.job = "";
      }
      this.noteAppsInUse();
      this.hub.setClientOnline(this.clientId, false);
      this.push();
    }, JOB_MS);
    return this.pushed();
  }

  private leaveLab(): unknown {
    this.isLabLeaving = true;
    window.setTimeout(() => {
      this.isLabLeaving = false;
      this.isLabJoined = false;
      this.isLabConnected = false;
      this.endTerminalsOf(DEMO_LAB_HUB_ID);
      this.runs.delete(DEMO_LAB_APP_ID);
      this.noteAppsInUse();
      this.push();
    }, JOB_MS);
    return this.pushed();
  }

  private leaveOffice(): unknown {
    this.isOfficeLeaving = true;
    window.setTimeout(() => {
      this.isOfficeLeaving = false;
      this.isOfficeJoined = false;
      if (this.overlay.hubId === DEMO_OFFICE_HUB_ID) {
        this.overlay.state = "off";
        this.overlay.address = "";
        this.overlay.job = "";
      }
      if (this.autoConnectHubId === DEMO_OFFICE_HUB_ID) {
        this.autoConnectHubId = "";
      }
      this.push();
    }, JOB_MS);
    return this.pushed();
  }

  private joinLab(): unknown {
    this.isLabJoined = true;
    this.isLabConnected = false;
    window.setTimeout(() => {
      this.isLabConnected = true;
      this.labConnectedAt = nowSeconds();
      this.runRound(DEMO_LAB_HUB_ID);
      this.push();
    }, LAB_CONNECT_MS);
    return this.pushed();
  }

  /** The sample hub's link and its QR code, as a path in module units. */
  private sampleHub(): unknown {
    const code = qrcode(0, "M");
    code.addData(DEMO_SAMPLE_HUB_LINK);
    code.make();
    const size = code.getModuleCount();
    let path = "";
    for (let row = 0; row < size; row += 1) {
      for (let column = 0; column < size; column += 1) {
        if (code.isDark(row, column)) {
          path += `M${column} ${row}h1v1h-1z`;
        }
      }
    }
    return {
      link: DEMO_SAMPLE_HUB_LINK,
      is_joined: this.isLabJoined,
      size,
      path,
    };
  }

  private join(link: string): unknown {
    if (link.trim() === DEMO_SAMPLE_HUB_LINK) {
      return this.joinLab();
    }
    const joined = this.hub.joinByLink(link);
    if (joined === null) {
      return {
        ...(this.state() as Record<string, unknown>),
        error: { code: "link_unreadable", params: {} },
      };
    }
    if (this.isJoined && joined !== this.clientId) {
      this.hub.setClientOnline(this.clientId, false);
    }
    this.clientId = joined;
    this.isJoined = true;
    return this.pushed();
  }

  /**
   * Connects the machine's network for a hub; once it is on, a round starts,
   * as at every network change.
   */
  private connectOverlay(hubId: string): unknown {
    if (this.overlay.state === "on" || this.overlay.job !== "") {
      return { code: "overlay_other_network", params: {} };
    }
    this.overlay.hubId = hubId;
    this.overlay.job = "connecting";
    window.setTimeout(() => {
      if (this.overlay.job !== "connecting") {
        return;
      }
      const engine = this.engineOf(hubId);
      this.overlay.job = "";
      this.overlay.state = "on";
      this.overlay.address = OVERLAY_CLIENT_ADDRESSES[engine] ?? "";
      this.runRound(hubId);
      this.noteOverlay(hubId, 1);
    }, OVERLAY_CONNECT_MS);
    return this.pushed();
  }

  private disconnectOverlay(): unknown {
    const hubId = this.overlay.hubId;
    this.overlay.job = "disconnecting";
    window.setTimeout(() => {
      this.overlay.job = "";
      this.overlay.state = "off";
      this.overlay.address = "";
      this.runRound(hubId);
      this.noteOverlay(hubId, -1);
    }, JOB_MS);
    return this.pushed();
  }

  /** Counts the client on the home hub's network, which its panel shows. */
  private noteOverlay(hubId: string, change: number): void {
    if (hubId === DEMO_HUB_ID) {
      this.hub.noteOverlayClient(this.overlay.network, change);
    } else {
      this.push();
    }
  }

  private fileAction(body: Record<string, unknown>): unknown {
    const action = textField(body, "action");
    if (action === "open_in_files") {
      this.notify("open_notice");
      return this.state();
    }
    if (action === "mount") {
      return this.mount(body);
    }
    if (action === "unmount") {
      const record = this.mounts.find(
        (held) => held.record_id === textField(body, "record_id"),
      );
      if (record !== undefined) {
        record.state = "unmounting";
        window.setTimeout(() => {
          record.state = "detached";
          record.is_attached = false;
          this.push();
        }, JOB_MS);
      }
    }
    return this.pushed();
  }

  /**
   * Starts or ends a viewer: Connect reads the seat password and makes the
   * forward, and the viewer page opens once `viewers` names the entry.
   */
  private desktopAction(body: Record<string, unknown>): unknown {
    const hubId = textField(body, "hub_id");
    const entryId = textField(body, "id");
    const key = `${hubId}/${entryId}`;
    if (textField(body, "action") === "connect") {
      this.desktopJobs.set(entryId, "connecting");
      window.setTimeout(() => {
        this.desktopJobs.delete(entryId);
        this.openViewers.add(key);
        this.push();
      }, JOB_MS);
    } else {
      this.openViewers.delete(key);
    }
    return this.pushed();
  }

  private closeViewersOf(hubId: string): void {
    for (const key of this.openViewers) {
      if (key.startsWith(`${hubId}/`)) {
        this.openViewers.delete(key);
      }
    }
  }

  private openTerminal(body: Record<string, unknown>): unknown {
    const hubId = textField(body, "hub_id");
    const deviceId = textField(body, "device_id");
    const sessionId = textField(body, "session_id");
    const cols = Number(body.cols ?? 80);
    const rows = Number(body.rows ?? 24);
    const held = [...this.terminals.values()].find(
      (terminal) => terminal.sessionId === sessionId,
    );
    if (held !== undefined) {
      window.setTimeout(() =>
        this.sendPiece(held, { data: base64(held.kept) }),
      );
      return { terminal_id: held.terminalId, session_id: held.sessionId };
    }
    const machine = this.machines().find(
      (row) => row.hub_id === hubId && row.device_id === deviceId,
    );
    if (machine === undefined) {
      return { code: "hub_unreachable" };
    }
    this.serial += 1;
    const terminalId = `terminal_${this.serial}`;
    const terminal: DemoTerminal = {
      terminalId,
      sessionId: `session_${this.serial}`,
      hubId,
      deviceId,
      title: machine.name,
      isViewer: body.is_viewer === true,
      isPersistent: false,
      isShared: false,
      isDropping: false,
      kept: "",
      shell: new DemoShell(
        {
          hostname: machine.hostname,
          account: textField(body, "account") || DEMO_ACCOUNT,
          platformOs: machine.platform_os,
          address: machine.address,
          metricsSeed: machine.metrics_seed,
          language: this.language,
        },
        (text) => this.takeOutput(terminalId, text),
        () => this.endTerminal(terminalId),
      ),
    };
    this.terminals.set(terminalId, terminal);
    terminal.shell.resize(cols, rows);
    window.setTimeout(() => {
      terminal.shell.start();
      this.push();
    }, SHELL_OPEN_MS);
    return { terminal_id: terminalId, session_id: terminal.sessionId };
  }

  private terminalOf(body: Record<string, unknown>): DemoTerminal | undefined {
    return this.terminals.get(textField(body, "terminal_id"));
  }

  private sendPiece(
    terminal: DemoTerminal,
    piece: Record<string, unknown>,
  ): void {
    for (const listener of this.listeners) {
      listener({ terminal: { id: terminal.terminalId, ...piece } });
    }
  }

  private takeOutput(terminalId: string, text: string): void {
    const terminal = this.terminals.get(terminalId);
    if (terminal === undefined || terminal.isDropping) {
      return;
    }
    terminal.kept = (terminal.kept + text).slice(-TERMINAL_KEPT_CHARS);
    this.sendPiece(terminal, { data: base64(text) });
  }

  /** Ends a session whose shell ended, as `exit` or Ctrl+D ends it. */
  private endTerminal(terminalId: string): void {
    const terminal = this.terminals.get(terminalId);
    if (terminal === undefined) {
      return;
    }
    this.sendPiece(terminal, { end: {} });
    this.terminals.delete(terminalId);
    window.setTimeout(() => this.push());
  }

  private endTerminalsOf(hubId: string): void {
    for (const terminal of [...this.terminals.values()]) {
      if (terminal.hubId === hubId) {
        terminal.shell.stop();
        this.endTerminal(terminal.terminalId);
      }
    }
  }

  private terminalInput(body: Record<string, unknown>): unknown {
    const data = new TextDecoder().decode(
      Uint8Array.from(atob(textField(body, "data")), (character) =>
        character.charCodeAt(0),
      ),
    );
    this.terminalOf(body)?.shell.input(data);
    return {};
  }

  private terminalResize(body: Record<string, unknown>): unknown {
    this.terminalOf(body)?.shell.resize(
      Number(body.cols ?? 80),
      Number(body.rows ?? 24),
    );
    return {};
  }

  private terminalPersist(body: Record<string, unknown>): unknown {
    const terminal = this.terminalOf(body);
    if (terminal !== undefined) {
      terminal.isPersistent = body.is_persistent === true;
      terminal.isShared = body.is_shared === true;
      this.push();
    }
    return {};
  }

  /**
   * Clears as the page asks: Ctrl+C, and the output dropped until the stream
   * has been quiet.
   */
  private terminalClear(body: Record<string, unknown>): unknown {
    const terminal = this.terminalOf(body);
    if (terminal === undefined) {
      return {};
    }
    terminal.isDropping = true;
    this.sendPiece(terminal, { clearing: true });
    terminal.shell.interrupt();
    window.setTimeout(() => {
      terminal.isDropping = false;
      this.sendPiece(terminal, { clearing: false });
      terminal.shell.reprompt();
    }, CLEAR_QUIET_MS);
    return {};
  }

  private terminalClose(body: Record<string, unknown>): unknown {
    const terminal = this.terminalOf(body);
    if (terminal !== undefined) {
      terminal.shell.stop();
      this.terminals.delete(terminal.terminalId);
      window.setTimeout(() => this.push());
    }
    return {};
  }

  private terminalStop(body: Record<string, unknown>): unknown {
    const terminal = [...this.terminals.values()].find(
      (held) => held.sessionId === textField(body, "session_id"),
    );
    if (terminal !== undefined) {
      terminal.shell.stop();
      this.terminals.delete(terminal.terminalId);
    }
    return {};
  }

  /** The system clipboard as far as a page holds it: the last text it put. */
  private clipboardRoute(body: Record<string, unknown> | null): unknown {
    if (body === null) {
      return { text: this.clipboard || this.word("clipboard_sample") };
    }
    this.clipboard = textField(body, "text");
    return {};
  }

  private mountDefault(entryId: string): string {
    const service = this.hub
      .serviceList(this.language)
      .services.find((held) => held.id === entryId);
    return `~/remote/${service?.device_name ?? ""}-${service?.title ?? ""}`;
  }

  private mount(body: Record<string, unknown>): unknown {
    const recordId = textField(body, "record_id");
    let record = this.mounts.find((held) => held.record_id === recordId);
    if (record === undefined) {
      this.serial += 1;
      const entryId = textField(body, "id");
      record = {
        record_id: `mount_${this.serial}`,
        hub_id: DEMO_HUB_ID,
        entry_id: entryId,
        path: textField(body, "path") || this.mountDefault(entryId),
        state: "pending",
        is_attached: false,
        code: "",
        params: {},
      };
      this.mounts.push(record);
    }
    const held = record;
    held.state = "mounting";
    window.setTimeout(() => {
      held.state = "mounted";
      held.is_attached = true;
      this.push();
    }, MOUNT_MS);
    return this.pushed();
  }
}
