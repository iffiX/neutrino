import type { ModuleDataPath } from "../hub/frontend/src/api_types";
import { demoEngineSpec } from "./demo_engines";
import { DEMO_ACCOUNT } from "./demo_modules";

/**
 * The data paths the sample machines report for a module, the ones its
 * Uninstall dialog offers to delete.
 */

/** The second account whose folder a program keeps, beside the default. */
const DEMO_SECOND_ACCOUNT = "xiaohong";

/** The size of Ollama's sample models: 38.2 GB. */
const OLLAMA_MODELS_BYTES = 41_015_747_379;

/** The size of another engine's sample models: 22 GB. */
const ENGINE_MODELS_BYTES = 23_622_320_128;

function dataPath(
  id: string,
  path: string,
  sizeBytes: number | null = null,
): ModuleDataPath {
  return { id, kind: "data", path, account: "", size_bytes: sizeBytes };
}

function accountData(account: string, path: string): ModuleDataPath {
  return { id: `account:${account}`, kind: "account_data", path, account };
}

function serviceAccount(account: string, home: string): ModuleDataPath {
  return {
    id: `service_account:${account}`,
    kind: "service_account",
    path: home,
    account,
  };
}

/** A module's sample data paths on a machine of a system; empty for a
 * module with none. */
export function demoDataPaths(
  module: string,
  platformOs: string,
): ModuleDataPath[] {
  const isWindows = platformOs === "windows";
  const state = isWindows
    ? "C:\\ProgramData\\Neutrino\\agent\\state"
    : "/var/lib/neutrino/agent";
  const join = (...parts: string[]) => parts.join(isWindows ? "\\" : "/");
  const home = (account: string) =>
    isWindows ? `C:\\Users\\${account}` : `/home/${account}`;
  const dataDir = join(state, `${module}_data`);
  const accountHome = isWindows ? "" : dataDir;
  if (module === "ollama") {
    return [
      dataPath("data", dataDir, 1_288_490),
      dataPath("models", join(dataDir, "models"), OLLAMA_MODELS_BYTES),
      serviceAccount("neutrino_ollama", accountHome),
    ];
  }
  if (demoEngineSpec(module) !== undefined) {
    return [
      dataPath("data", dataDir, 1_048_576),
      dataPath("models", join(dataDir, "models"), ENGINE_MODELS_BYTES),
      serviceAccount(`neutrino_${module}`, accountHome),
    ];
  }
  if (module === "comfyui") {
    return [
      dataPath("data", dataDir, 2_684_354_560),
      dataPath("models", join(dataDir, "data", "models"), 13_421_772_800),
      dataPath("output", join(dataDir, "data", "output"), 734_003_200),
      serviceAccount("neutrino_comfyui", accountHome),
    ];
  }
  if (module === "opencode") {
    const folder = isWindows
      ? ["AppData", "Local", "Neutrino", "agent", module]
      : [".local", "share", "neutrino", "agent", module];
    return [DEMO_ACCOUNT, DEMO_SECOND_ACCOUNT].map((account) =>
      accountData(account, join(home(account), ...folder)),
    );
  }
  if (module === "gitea" && platformOs !== "linux") {
    return [
      dataPath("data", dataDir, 52_428_800),
      dataPath(
        "repositories",
        join(dataDir, "data", "gitea_repositories"),
        2_147_483_648,
      ),
    ];
  }
  return [];
}
