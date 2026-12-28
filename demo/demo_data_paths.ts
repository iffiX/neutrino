import type { ModuleDataPath } from "../hub/frontend/src/api_types";
import { DEMO_ACCOUNT } from "./demo_modules";

/**
 * The data paths the sample machines report for a module, the ones its
 * Uninstall dialog offers to delete.
 */

/** The second account whose folder a program keeps, beside the default. */
const DEMO_SECOND_ACCOUNT = "xiaohong";

/** The size of Ollama's sample models: 38.2 GB. */
const OLLAMA_MODELS_BYTES = 41_015_747_379;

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
  if (module === "ollama") {
    const paths = [
      dataPath("models", join(state, "ollama", "models"), OLLAMA_MODELS_BYTES),
      dataPath("data", join(state, "ollama"), 1_288_490),
    ];
    return isWindows
      ? paths
      : [...paths, serviceAccount("neutrino_ollama", join(state, "ollama"))];
  }
  if (module === "comfyui") {
    const data = join(state, "comfyui", "data");
    return [
      dataPath("models", join(data, "models"), 13_421_772_800),
      dataPath("outputs", join(data, "output"), 734_003_200),
      dataPath("data", data, 2_684_354_560),
      dataPath("venv", join(state, "comfyui", "venv"), 6_120_328_806),
      serviceAccount("neutrino_comfyui", join(state, "comfyui")),
    ];
  }
  if (module === "opencode") {
    return [DEMO_ACCOUNT, DEMO_SECOND_ACCOUNT].map((account) =>
      accountData(account, join(home(account), ".config", "opencode")),
    );
  }
  if (module === "gitea") {
    return [
      dataPath(
        "repositories",
        join(state, "gitea", "data", "gitea-repositories"),
        2_147_483_648,
      ),
      dataPath("data", join(state, "gitea", "data"), 52_428_800),
      serviceAccount("neutrino_gitea", join(state, "gitea")),
    ];
  }
  return [];
}
