"""Fixed values of the DeepSeek Harness module."""

# The runner a recipe names, the module's name on the wire, and the title its
# services carry.
DSH_RUNNER = "dsh"
DSH_NAME = "dsh"
DSH_TITLE = "DeepSeek Harness"

# Each account's own directory, under its home, by system: npm installs DSH
# into its prefix ``npm`` there, as CloudCLI's install does.
DSH_ACCOUNT_PARTS = {
    "linux": (".local", "share", "neutrino", "agent", "dsh"),
    "darwin": ("Library", "Application Support", "Neutrino", "agent", "dsh"),
    "windows": ("AppData", "Local", "Neutrino", "agent", "dsh"),
}
# Where the npm package lands under the prefix, and the launcher it runs.
DSH_PACKAGE_PARTS = ("node_modules", "@deepseek-ai", "dsh")
DSH_BIN_PARTS = ("lib", "bin.js")

# Linux: an account's npm install runs as a transient service of its own;
# Windows: as a task of its own.
DSH_INSTALL_UNIT_PREFIX = "neutrino_dsh_install_"
DSH_INSTALL_TASK_PREFIX = "neutrino_dsh_install_"

# DSH listens on loopback alone, on a port the agent picks, and the
# forwarder's port is taken from this one up.
DSH_UPSTREAM_HOST = "127.0.0.1"
DSH_BASE_PORT = 3080
# The profile ``dsh web`` runs, and its flags.
DSH_PROFILE_WEB = "web"
DSH_FLAG_HOST = "--host"
DSH_FLAG_PORT = "--port"
DSH_FLAG_NO_OPEN = "--no-open"
DSH_FLAG_TRUSTED_HOST = "--trusted-host"
# What the Linux template unit reads one instance's launcher, port and
# trusted host from; the last is split into its words, none while empty.
DSH_ENV_BIN = "NEUTRINO_DSH_BIN"
DSH_ENV_PORT = "NEUTRINO_DSH_PORT"
DSH_ENV_TRUSTED = "NEUTRINO_DSH_TRUSTED"
# The service's umask: every file DSH writes is the account's alone.
DSH_UMASK = "077"
# On Linux, the Documents folder ``xdg-user-dir`` gives where the account's
# ``user-dirs.dirs`` names none; DSH's first workspace goes under it.
DSH_DOCUMENTS_VARIABLE = "XDG_DOCUMENTS_DIR"
DSH_DOCUMENTS_DIR_NAME = "Documents"

# The line DSH prints at each start, its launch token in the query.
DSH_LAUNCH_LINE_PREFIX = "dsh web:"
DSH_LAUNCH_TOKEN_PARAMETER = "token"
# How much of an instance's log file the launch token is looked for in.
DSH_LAUNCH_LOG_TAIL_BYTES = 1024 * 1024
# How long the one request that trades the launch token for DSH's cookie
# waits for DSH; the forwarder's other requests wait as every forwarder's do.
DSH_EXCHANGE_TIMEOUT_S = 30
# How long one read of the unit's journal may take.
DSH_JOURNAL_TIMEOUT_S = 10
# DSH's own login cookie: this prefix and the base64url of the SHA-256 of
# the request's ``Host``; the root that trades the launch token for it, and
# the route that makes an API login from it, which no browser reaches.
DSH_COOKIE_PREFIX = "dsh-auth-"
# The SameSite attribute the entry's cookie carries, every forwarder's.
DSH_COOKIE_SAME_SITE = "SameSite=Lax"
# The page a token that verifies is answered with; the path is inserted as a
# JSON string.
DSH_SIGN_IN_PAGE = (
    '<!doctype html><meta charset="utf-8"><title>DeepSeek Harness</title>'
    "<script>location.replace(%s);</script>"
)
DSH_HOME_PATH = "/"
DSH_CONNECT_PATH = "/connect"

# DSH's own folder in the account's home, and the files the gateway is
# written into: the line of ``.env`` and the provider of each profile's patch.
DSH_HOME_DIR_NAME = ".dsh"
DSH_ENV_FILE_NAME = ".env"
DSH_PROFILES_DIR_NAME = "profiles"
DSH_PATCH_FILE_NAME = "cordis.patch.yml"
DSH_PROFILES = ("web", "headless", "acp", "desktop")
DSH_KEY_VARIABLE = "NEUTRINO_GATEWAY_KEY"
DSH_PROVIDER_ID = "neutrino"
DSH_PROVIDER = {
    "displayName": "Neutrino",
    "api": "openai-completions",
    "apiKeyEnv": DSH_KEY_VARIABLE,
    "compat": {"supportsDeveloperRole": False, "maxTokensField": "max_tokens"},
}
DSH_GATEWAY_PATH = "/v1"
# The keys of a model the agent writes into the provider; every other key a
# model holds is the person's.
DSH_MODEL_KEYS = ("id", "contextWindow", "maxTokens")
# The script that edits the patch files with DSH's own YAML library, written
# beside ``node`` in the module's directory, and how long one run may take.
DSH_PATCH_SCRIPT_NAME = "patch.mjs"
DSH_PATCH_TIMEOUT_S = 60
# The gateway records, one per account, root's alone.
DSH_RECORDS_DIR_NAME = "records"
# pnpm, unpacked from npm's tarball under the module's directory, and the
# launcher the agent writes in the folder the service's PATH names, which
# runs pnpm with the module's Node.js.
DSH_PNPM_DIR_NAME = "pnpm"
DSH_PNPM_SCRIPT_PARTS = ("bin", "pnpm.mjs")
DSH_LAUNCHER_DIR_NAME = "bin"
DSH_PNPM_LAUNCHER_NAME = "pnpm"
DSH_PNPM_LAUNCHER_NAME_WINDOWS = "pnpm.cmd"
# The folder of the Visual C++ runtime's DLLs on Windows, which the
# service's PATH names.
DSH_VC_RUNTIME_DIR_NAME = "vc_runtime"
# What a failed write or take-out of the gateway is, and how long its
# detail runs.
DSH_GATEWAY_FAILED = "dsh_gateway_failed"
DSH_FAILURE_DETAIL_CHARS = 400

# The fields one instance's record holds, the version npm installed into its
# prefix among them, and the ones its forwarder serves.
DSH_RECORD_FIELDS = (
    "account",
    "port",
    "upstream_port",
    "secret",
    "local_name",
    "cookie_name",
    "version",
)
DSH_FORWARDER_FIELDS = DSH_RECORD_FIELDS[:-1]

# The script ``patch.mjs``: it reads its order as JSON on standard input,
# ``{require_from, files, provider, model_keys, kept, entries_made,
# made_files}``, edits each file with the ``yaml`` package Node.js resolves
# from ``require_from``, and prints JSON of what it found and did per file.
# With a provider it puts it under ``config.providers.neutrino`` of the entry
# ``llm-pi-ai``, adding the entry and the file where there is none; each of
# its models keeps every key outside ``model_keys`` that the model held in
# the file, or that ``kept`` names for the file and the model. With none it
# takes the provider out and reports each model's keys outside
# ``model_keys`` as ``model_fields``, and takes the entry and the file out
# too where it made them and they hold nothing else: ``made_files`` names the
# files the agent made, ``entries_made`` each file whose entry it made.
DSH_PATCH_SCRIPT = r"""import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const order = JSON.parse(fs.readFileSync(0, 'utf8'));
const YAML = createRequire(order.require_from)('yaml');
const ENTRY = 'llm-pi-ai';
const PROVIDER = ['config', 'providers', 'neutrino'];
const MODEL_KEYS = order.model_keys || [];
const result = {};

function entryOf(doc) {
  for (const item of doc.contents.items) {
    if (YAML.isMap(item) && item.get('id') === ENTRY) return item;
  }
  return null;
}

function isEmpty(node) {
  return node === undefined || node === null || (YAML.isCollection(node) && node.items.length === 0);
}

function checkShape(file, entry) {
  if (!entry) return;
  const steps = [['config', 'a map'], ['providers', 'a map'], ['neutrino', 'a map']];
  let node = entry;
  const at = [];
  for (const [key, kind] of steps) {
    node = node.get(key, true);
    at.push(key);
    if (node === undefined || node === null) return;
    if (!YAML.isMap(node)) throw new Error(file + ': ' + at.join('.') + ' of ' + ENTRY + ' is not ' + kind);
  }
  const models = node.get('models', true);
  if (models !== undefined && models !== null && !YAML.isSeq(models)) {
    throw new Error(file + ': config.providers.neutrino.models of ' + ENTRY + ' is not a list');
  }
}

function modelFields(doc, entry) {
  const provider = (((doc.toJS() || [])[doc.contents.items.indexOf(entry)] || {}).config || {}).providers || {};
  const models = (provider.neutrino || {}).models;
  const fields = {};
  for (const model of Array.isArray(models) ? models : []) {
    if (!model || typeof model !== 'object' || typeof model.id !== 'string') continue;
    const own = {};
    for (const [key, value] of Object.entries(model)) if (!MODEL_KEYS.includes(key)) own[key] = value;
    if (Object.keys(own).length) fields[model.id] = own;
  }
  return fields;
}

function patchFile(file) {
  const isPresent = fs.existsSync(file);
  const text = isPresent ? fs.readFileSync(file, 'utf8') : '';
  const doc = text.trim() ? YAML.parseDocument(text) : new YAML.Document([]);
  if (doc.errors.length) throw new Error(file + ': ' + doc.errors[0].message);
  if (!YAML.isSeq(doc.contents)) throw new Error(file + ': the patch is not a list');
  let entry = entryOf(doc);
  const hadEntry = entry !== null;
  checkShape(file, entry);
  let found = {};
  if (order.provider) {
    if (!entry) {
      entry = doc.createNode({ id: ENTRY });
      doc.contents.add(entry);
    }
    const held = modelFields(doc, entry);
    const kept = (order.kept || {})[file] || {};
    const models = order.provider.models.map((model) => ({ ...model, ...(kept[model.id] || {}), ...(held[model.id] || {}) }));
    entry.setIn(PROVIDER, doc.createNode({ ...order.provider, models }));
  } else if (entry && entry.hasIn(PROVIDER)) {
    found = modelFields(doc, entry);
    entry.deleteIn(PROVIDER);
    if (isEmpty(entry.getIn(['config', 'providers'], true))) entry.deleteIn(['config', 'providers']);
    if (isEmpty(entry.get('config', true))) entry.delete('config');
    if ((order.entries_made || {})[file] && entry.items.length === 1) {
      doc.contents.items.splice(doc.contents.items.indexOf(entry), 1);
    }
  } else {
    result[file] = { is_present: isPresent, has_entry: hadEntry, is_changed: false };
    return;
  }
  const out = String(doc);
  if (!order.provider && !isPresent) {
    result[file] = { is_present: false, has_entry: hadEntry, is_changed: false };
    return;
  }
  if (!order.provider && (order.made_files || []).includes(file) && doc.contents.items.length === 0) {
    fs.rmSync(file, { force: true });
    result[file] = { is_present: isPresent, has_entry: hadEntry, is_changed: true, is_removed: true, model_fields: found };
    return;
  }
  if (out !== text) {
    fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 });
    fs.writeFileSync(file + '.new', out, { mode: 0o600 });
    fs.renameSync(file + '.new', file);
  }
  result[file] = { is_present: isPresent, has_entry: hadEntry, is_changed: out !== text, model_fields: found };
}
try {
  for (const file of order.files) patchFile(file);
  process.stdout.write(JSON.stringify(result));
} catch (error) {
  process.stderr.write(String((error && error.message) || error));
  process.exitCode = 1;
}
"""
