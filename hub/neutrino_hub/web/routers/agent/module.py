"""The Modules page of a device, and one door for every module block.

``/api/agent/module`` reads every module a device could host, each as its
agent last reported it beside what the hub asks of it, with the words of
its source chip and its kind chip, and its four presses write one ``want``
each into ``config/devices/<id>/modules.json``: install ``installed``, start
``running``, stop ``stopped``, uninstall ``absent``. A command line program,
such as Codex, has no Start or Stop, and its install writes ``running``.
The state is pushed at once, and what the machine reports afterwards is
shown, each row with its module's task as the agent reports it; a task's
lines arrive on a ``log`` stream the agent opens, which the list names by
its hub task.

The file share, the git server and the container engine are hosted by
devices, one desired state per device per module under ``config/``, and
each module's block is built here: the per-device read, the push, and the
import that turns what the machine's latest report carries into the hub's
configuration where the hub holds none yet, plus the helpers the block's
own routes share: a configuration is checked on the agent before it is
stored and pushed, and an imperative verb runs on the agent to its close
and answers the device's fresh view.

Every refusal is ``{code, params}``; a device whose agent holds no socket
cannot be edited or driven, and says so with ``agent_offline``.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import ValidationError

from neutrino_hub.exceptions import (
    AgentOfflineError,
    StreamRefusedError,
    VaultLockedError,
)
from neutrino_hub.modules.channel.constants import (
    CHANNEL_MODULE_CONFIGURED_WANTS,
    CHANNEL_MODULE_PRESENT_STATES,
    CHANNEL_MODULE_RETRIED_STATES,
    CHANNEL_MODULE_STATE_ABSENT,
    CHANNEL_MODULE_STATE_INSTALLED,
    CHANNEL_MODULE_STATE_RUNNING,
    CHANNEL_MODULE_STATE_STOPPED,
    CHANNEL_MODULE_WANTS,
    CHANNEL_READ_VERBS,
    CHANNEL_STREAM_COMMAND,
    CHANNEL_VERB_FOLDER,
    CHANNEL_VERB_JOURNAL,
    CHANNEL_VERB_VALIDATE,
)
from neutrino_hub.modules.devices.constants import (
    DEVICE_AGENT_MODULES,
    DEVICE_ASTRBOT_MODULE,
    DEVICE_AYAKALEAF_MODULE,
    DEVICE_COMFYUI_MODULE,
    DEVICE_CONFLICT_MARK_SUFFIX,
    DEVICE_HERMES_WEBUI_MODULE,
    DEVICE_METHOD_AGENT,
    DEVICE_METHOD_CONTAINER,
    DEVICE_PODMAN_MACHINE_KEY,
    DEVICE_PODMAN_MODULE,
    DEVICE_SAMBA_MODULE,
    DEVICE_VSCODE_MODULE,
    DEVICE_VSCODE_TERMS_KEY,
    DEVICE_MODULE_COMMAND_TIMEOUT_S,
    DEVICE_MODULE_REPORT_WAIT_S,
    DEVICE_MODULE_VALIDATE_TIMEOUT_S,
)
from neutrino_hub.modules.devices.auto_update import (
    auto_update_device,
    is_auto_update,
)
from neutrino_hub.modules.devices.engine_providers import ensure_engine_key
from neutrino_hub.modules.devices.module_releases import (
    is_locked,
    is_persons_package,
    persons_versions,
    reported_newest_run,
)
from neutrino_hub.modules.clients.ai_keys import (
    apply_keys,
    mint_module_key,
    revoke_instance_keys,
    revoke_module_key,
    settle_instance_keys,
)
from neutrino_hub.modules.devices.catalog import (
    module_capabilities,
    module_kind,
    module_source,
    read_module_catalog,
    resolve_module,
)
from neutrino_hub.modules.devices import astrbot, ayakaleaf, comfyui, hermes_webui
from neutrino_hub.modules.devices.machine_memory import memory_need
from neutrino_hub.modules.devices.module_table import (
    account_layer_names,
    command_line_program_names,
    engine_module_names,
    gateway_instance_names,
    gateway_module_names,
)
from neutrino_hub.modules.devices.manifests import (
    chosen_components,
    entry_components,
    entry_requires,
    is_digest_checked,
    is_obsolete,
    load_module_manifests,
    module_components,
    manifest_methods,
    missing_requirement,
    platform_keys,
    release_parts,
    resolve_platform_entry,
    supported_components,
    uninstall_line,
)
from neutrino_hub.modules.devices.registry import DeviceRegistry, ManagedDevice
from neutrino_hub.modules.devices.retry_marks import DeviceRetryMarks
from neutrino_hub.modules.services.constants import SERVICES_PUBLISHED_MODULES
from neutrino_hub.utils.json_file import CONFIG_WRITE_LOCK
from neutrino_hub.web.channel_serve import module_task_label
from neutrino_hub.web.dependencies import (
    get_runtime,
    require_default_account,
    require_session,
)
from neutrino_hub.web.constants import WEB_JOURNAL_LINE_LIMIT
from neutrino_hub.web.models import (
    ApplyResult,
    ChannelModuleFailedStep,
    ChannelModuleTask,
    DeviceModuleListView,
    DeviceModuleRequest,
    DeviceModuleView,
    DeviceRequest,
    JournalView,
    ModuleAutoUpdateRequest,
    ModuleCatalogEntryView,
    ModuleCatalogView,
    ModuleComponentView,
    ModuleComponentsRequest,
    ModuleUninstallRequest,
    ModuleVersionEntryView,
    ModuleVersionRequest,
    ModuleVersionView,
    PodmanMemoryNeedView,
)
from neutrino_hub.web.panel_runtime import PanelRuntime
from neutrino_hub.web.web_share_access import end_device_shares

router = APIRouter(
    prefix="/api/agent/module",
    tags=["module"],
    dependencies=[Depends(require_session), Depends(require_default_account)],
)

CODE_AGENT_OFFLINE = "agent_offline"
CODE_DEVICE_UNKNOWN = "device_unknown"
CODE_COMMAND_FAILED = "command_failed"
CODE_MODULE_UNKNOWN = "module_unknown"
CODE_MODULE_NOT_OPTIONAL = "module_not_optional"
CODE_MODULE_NOT_SERVICE = "module_not_service"
CODE_NO_PLATFORM_BUILD = "no_platform_build"
CODE_MODULE_CONFIGURED = "module_configured"
CODE_TERMS_NOT_ACCEPTED = "terms_not_accepted"
CODE_CONFIG_UNWRITABLE = "config_unwritable"
CODE_MODULE_IN_USE = "module_in_use"
CODE_VERSION_UNKNOWN = "version_unknown"
CODE_VERSION_LOCKED = "version_locked"
CODE_VERSION_OLDER_THAN_RUN = "version_older_than_run"
CODE_MODULE_OBSOLETE = "module_obsolete"
CODE_COMPONENT_UNKNOWN = "component_unknown"
CODE_COMPONENT_UNSUPPORTED = "component_unsupported"
CODE_COMPONENTS_EMPTY = "components_empty"
CODE_NETWORK_APP_NOT_CHOSEN = "network_app_not_chosen"
# What every press on a module is refused with while the machine reports a
# person's copy the module cannot run beside.
CODE_MODULE_CONFLICT = "module_conflict"
# The fields a row's conflict carries, as the agent reports them.
CONFLICT_FIELDS = ("name", "version", "source")
# What an uninstall naming a data path the row does not report is refused
# with, and the fields a row's data path carries as text.
CODE_MODULE_DATA_UNKNOWN = "module_data_unknown"
DATA_PATH_FIELDS = ("id", "kind", "path", "account")
# What the file share's folder read refuses a share's folder with.
CODE_SHARE_PATH_MISSING = "share_path_missing"
CODE_SHARE_PATH_LINK = "share_path_link"
SHARE_FOLDER_CODES = (CODE_SHARE_PATH_MISSING, CODE_SHARE_PATH_LINK)

# What a module reads as until its agent has said.
STATE_UNKNOWN = "unknown"


@dataclass
class DeviceModuleContext:
    """One device as a module's routes see it.

    Attributes:
        key: The device key.
        device: The stored device.
        module: The module name.
        config: The module's stored configuration for this device.
        want: What the hub asks of the module here; empty when it asks
            nothing.
        is_online: Whether its agent holds a socket.
        host: Where the device is.
        state: The module's state on the machine, as last reported.
        is_active: Whether its unit runs, as last reported.
        code: Why it failed, typed.
        params: What the wording names.
        details: The live reads the last report carried.
        task: The module's last task as the machine reports it; None before
            its first.
        conflict: The person's copy the module cannot run beside, as the
            machine reports it; None for none.
    """

    key: str
    device: ManagedDevice
    module: str
    config: dict = field(default_factory=dict)
    want: str = ""
    is_online: bool = False
    host: str = ""
    state: str = STATE_UNKNOWN
    is_active: bool = False
    code: str = ""
    params: dict = field(default_factory=dict)
    details: dict = field(default_factory=dict)
    task: "dict | None" = None
    conflict: "dict | None" = None

    def fields(self) -> dict:
        """What every per-device view carries beside its own fields."""
        return {
            "device_id": self.key,
            "host": self.host,
            "is_online": self.is_online,
            "state": self.state,
            "code": self.code,
            "params": dict(self.params),
            "task": self.task,
        }

    def observe(self, runtime: PanelRuntime) -> None:
        """Read the module's state again from the device's latest report."""
        observed = module_status(runtime, self.key, self.module)
        self.state = observed["state"]
        self.is_active = observed["is_active"]
        self.code = observed["code"]
        self.params = observed["params"]
        self.details = observed["details"]
        self.task = observed["task"]
        self.conflict = observed["conflict"]


@router.get("", response_model=DeviceModuleListView)
def list_modules(
    device_id: str, runtime: PanelRuntime = Depends(get_runtime)
) -> DeviceModuleListView:
    """Read every module a device could run, and where each stands.

    Args:
        device_id: The device, from the query.
        runtime: The shared runtime, for what the agent last reported.

    Returns:
        The modules, unsupported ones included so the panel can say why,
        each with the identity of its branch for the device's platform,
        what the hub asks of it and the task carrying its install or
        uninstall lines, when one has run.

    Raises:
        HTTPException: 404 ``device_unknown`` when no device has the id.
    """
    device = _require_device(device_id)
    key = device.id
    platform = runtime.device_platform.get(key, {})
    keys = platform_keys(platform)
    manifests = load_module_manifests()
    modules = []
    for name, manifest in manifests.items():
        _, entry = resolve_platform_entry(manifest, platform)
        resolved = resolve_module(manifest, platform)
        is_carried = DEVICE_METHOD_AGENT in manifest_methods(manifest)
        reported = module_status(runtime, key, name, manifest=manifest)
        modules.append(
            DeviceModuleView(
                name=name,
                title=resolved["title"],
                description=resolved["description"],
                runner=resolved["runner"],
                method=resolved["method"],
                source=module_source(resolved["method"]),
                kind=module_kind(name),
                is_data_forward_only=manifest.get("is_data_forward_only") is True,
                capabilities=module_capabilities(name, manifest, entry),
                components=component_views(
                    manifest, entry, platform, runtime.desired_states, key, name
                ),
                is_obsolete=is_obsolete(manifest),
                is_digest_checked=is_digest_checked(manifest, entry),
                # With no platform reported yet, nothing is ruled out: the
                # agent will say what it cannot do once it beats.
                is_supported=(
                    is_runnable(manifests, entry, platform, manifest)
                    if keys and not is_carried
                    else True
                ),
                uninstall_data=uninstall_line(manifest, platform),
                requires=entry_requires(entry),
                publisher=resolved["publisher"],
                want=(
                    runtime.desired_states.agent_module_want(key, name)
                    if is_carried
                    else runtime.desired_states.want_of(key, name)
                ),
                is_configured=bool(runtime.desired_states.read(key, name)),
                is_without_accounts=(
                    name in account_layer_names()
                    and not runtime.desired_states.enabled_accounts(key, name)
                ),
                task_id=module_task_id(runtime, key, name),
                is_carried=is_carried,
                is_shown=is_shown(
                    device,
                    name,
                    reported["state"],
                    is_carried,
                    is_module_obsolete=is_obsolete(manifest),
                ),
                **{**reported, "details": panel_details(reported["details"])},
            )
        )
    return DeviceModuleListView(
        modules=modules,
        is_agent_managed=device.is_managed,
        is_agent_online=runtime.agent_sessions.is_online(key),
        memory_need=podman_memory_need(runtime, key),
    )


def is_runnable(
    manifests: dict, entry: "dict | None", platform: dict, manifest: "dict | None"
) -> bool:
    """Whether a machine runs a module: its platform has the module's entry,
    each module the entry requires has one too, and the machine can install
    one of a module's components."""
    if entry is None or missing_requirement(manifests, entry, platform):
        return False
    if module_components(manifest):
        return bool(supported_components(manifest, entry, platform))
    return True


def component_views(
    manifest: dict,
    entry: "dict | None",
    platform: dict,
    store,
    key: str,
    module: str,
) -> list:
    """The components of one module on one machine, as its checkboxes show them.

    Args:
        manifest: The module's manifest.
        entry: Its entry for the machine's platform.
        platform: The tuple the machine reported.
        store: The :class:`DesiredStateStore` the machine's files are in.
        key: The device.
        module: The module.

    Returns:
        One view per component the entry installs, in the manifest's
        order; empty for a module whose manifest names no ``components``
        or for no entry, and one view for a module that names one
        component, whose checkbox the panel hides.
    """
    components = module_components(manifest)
    supported = supported_components(manifest, entry, platform)
    chosen = chosen_components(
        manifest, entry, platform, store.components_of(key, module)
    )
    return [
        ModuleComponentView(
            id=name,
            title=dict(components[name]["title"]),
            capabilities=list(components[name]["capabilities"]),
            is_supported=name in supported,
            is_chosen=name in chosen,
        )
        for name in entry_components(manifest, entry)
    ]


def is_shown(
    device: ManagedDevice,
    name: str,
    state: str,
    is_carried: bool,
    *,
    is_module_obsolete: bool = False,
) -> bool:
    """Whether the machine page shows one module's tab.

    Args:
        device: The stored device, whose ``shown_modules`` the catalog's
            cards write.
        name: The module.
        state: The module's state as last reported.
        is_carried: Whether the agent's package carries it.
        is_module_obsolete: Whether the module is no longer supported.

    Returns:
        True for a carried module, for one that is not ``absent`` on the
        machine, and for one the catalog's cards checked; for a module no
        longer supported, only while it is not ``absent``, a checked card
        standing for it while its state is unknown.
    """
    if is_carried:
        return True
    if is_module_obsolete and state == CHANNEL_MODULE_STATE_ABSENT:
        return False
    if name in device.shown_modules:
        return True
    return state not in (STATE_UNKNOWN, CHANNEL_MODULE_STATE_ABSENT)


@router.get("/catalog", response_model=ModuleCatalogView)
def module_catalog(
    device_id: str, runtime: PanelRuntime = Depends(get_runtime)
) -> ModuleCatalogView:
    """Read the module catalog for one machine: every module by its activity.

    Args:
        device_id: The device, from the query.
        runtime: The shared runtime.

    Returns:
        The categories in their order and the modules the hub has a
        manifest of in the catalog's order, a module no longer supported
        only where its tab shows, each with whether the machine's
        platform has an entry, whether the agent carries it, whether its tab
        is on the page, and its state as last reported.

    Raises:
        HTTPException: 404 ``device_unknown``.
    """
    device = _require_device(device_id)
    key = device.id
    platform = runtime.device_platform.get(key, {})
    keys = platform_keys(platform)
    manifests = load_module_manifests()
    catalog = read_module_catalog()
    rows = []
    for item in catalog.get("modules") or []:
        name = str(item.get("name", "") or "")
        manifest = manifests.get(name)
        if manifest is None:
            continue
        _, entry = resolve_platform_entry(manifest, platform)
        is_carried = DEVICE_METHOD_AGENT in manifest_methods(manifest)
        state = module_status(runtime, key, name, manifest=manifest)["state"]
        is_module_obsolete = is_obsolete(manifest)
        is_module_shown = is_shown(
            device, name, state, is_carried, is_module_obsolete=is_module_obsolete
        )
        if is_module_obsolete and not is_module_shown:
            continue
        rows.append(
            ModuleCatalogEntryView(
                name=name,
                title=str(manifest.get("title", "") or name),
                category=str(item.get("category", "") or ""),
                is_supported=(
                    is_runnable(manifests, entry, platform, manifest)
                    if keys and not is_carried
                    else True
                ),
                is_carried=is_carried,
                is_shown=is_module_shown,
                state=state,
                requires=entry_requires(entry),
                capabilities=module_capabilities(name, manifest, entry),
                is_obsolete=is_module_obsolete,
            )
        )
    return ModuleCatalogView(
        categories=[str(name) for name in catalog.get("categories") or []],
        modules=rows,
    )


@router.get("/version", response_model=ModuleVersionView)
def module_version(
    device_id: str, module: str, runtime: PanelRuntime = Depends(get_runtime)
) -> ModuleVersionView:
    """Read one module's versions on one machine.

    Args:
        device_id: The device, from the query.
        module: The module, from the query.
        runtime: The shared runtime.

    Returns:
        The version installed, the machine's choice, the tested and the
        newest, whether the version is locked, every version the machine may
        choose, and when the feeds were last read.

    Raises:
        HTTPException: 404 ``device_unknown``, ``module_unknown``.
    """
    key = _require_device(device_id).id
    manifest = load_module_manifests().get(module)
    if manifest is None:
        raise _refusal(status.HTTP_404_NOT_FOUND, CODE_MODULE_UNKNOWN, name=module)
    return _version_view(runtime, key, module, manifest)


@router.post("/version/set", response_model=ModuleVersionView)
def set_module_version(
    request: ModuleVersionRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> ModuleVersionView:
    """Write one machine's choice of a module's version and push the state.

    Args:
        request: The device, the module and the version; empty follows the
            tested one.
        runtime: The shared runtime.

    Returns:
        The versions afterwards.

    Raises:
        HTTPException: 404 ``device_unknown``, ``module_unknown``; 400
            ``version_unknown {version}`` for a version the feeds did not
            list for the machine's platform; 409 ``version_locked {module}``
            for a module whose version is locked, a person's Podman among
            them, ``version_older_than_run {module, version, newest_run}``
            for a version older than the newest the module has run at on a
            module whose data moves forward only, the tested one for an
            empty ``version``, ``module_obsolete {module}`` for a module no
            longer supported, ``agent_offline``; 500 ``config_unwritable``.
    """
    key = _require_device(request.device_id).id
    module = request.module
    manifest = load_module_manifests().get(module)
    if manifest is None:
        raise _refusal(status.HTTP_404_NOT_FOUND, CODE_MODULE_UNKNOWN, name=module)
    _refuse_obsolete(manifest, module)
    require_no_conflict(runtime, key, module)
    platform = runtime.device_platform.get(key, {})
    _, entry = resolve_platform_entry(manifest, platform)
    details = module_status(runtime, key, module, manifest=manifest)["details"]
    if is_locked(manifest, entry) or is_persons_package(details):
        raise _refusal(status.HTTP_409_CONFLICT, CODE_VERSION_LOCKED, module=module)
    versions = runtime.module_releases.versions(module, platform)
    listed = {row["version"] for row in versions}
    if request.version and request.version not in listed:
        raise _refusal(
            status.HTTP_400_BAD_REQUEST, CODE_VERSION_UNKNOWN, version=request.version
        )
    target = request.version or _tested_version(runtime, module, platform)
    newest_run = _newest_run(runtime, key, module, manifest)
    if is_older_than_run(manifest, target, newest_run):
        raise _refusal(
            status.HTTP_409_CONFLICT,
            CODE_VERSION_OLDER_THAN_RUN,
            module=module,
            version=target,
            newest_run=newest_run,
        )
    if not runtime.agent_sessions.is_online(key):
        raise _refusal(status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=key)
    store = runtime.desired_states
    try:
        with CONFIG_WRITE_LOCK:
            unnamed_want = _want_as_reported(runtime, key, module)
            store.set_version(key, module, request.version, unnamed_want=unnamed_want)
            is_newest = bool(versions) and target == versions[0]["version"]
            if not is_newest and is_auto_update(store.modules(key).get(module), module):
                store.set_auto_update(key, module, False, unnamed_want=unnamed_want)
    except OSError as error:
        raise _config_unwritable(error) from error
    push_state(runtime, key)
    return _version_view(runtime, key, module, manifest)


@router.post("/version/auto_update/set", response_model=ModuleVersionView)
def set_module_auto_update(
    request: ModuleAutoUpdateRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> ModuleVersionView:
    """Write one machine's switch of a module's automatic update.

    Turned on, the switch writes the newest listed version as the machine's
    choice and pushes the state where the version moves the module forward
    (module_install.md, "Module versions").

    Args:
        request: The device, the module and the switch.
        runtime: The shared runtime.

    Returns:
        The versions afterwards.

    Raises:
        HTTPException: 404 ``device_unknown``, ``module_unknown``; 409
            ``version_locked {module}`` for a module whose version is
            locked, a person's Podman among them, ``module_obsolete
            {module}`` for a module no longer supported, ``agent_offline``;
            500 ``config_unwritable``.
    """
    key = _require_device(request.device_id).id
    module = request.module
    manifest = load_module_manifests().get(module)
    if manifest is None:
        raise _refusal(status.HTTP_404_NOT_FOUND, CODE_MODULE_UNKNOWN, name=module)
    _refuse_obsolete(manifest, module)
    require_no_conflict(runtime, key, module)
    platform = runtime.device_platform.get(key, {})
    _, entry = resolve_platform_entry(manifest, platform)
    details = module_status(runtime, key, module, manifest=manifest)["details"]
    if is_locked(manifest, entry) or is_persons_package(details):
        raise _refusal(status.HTTP_409_CONFLICT, CODE_VERSION_LOCKED, module=module)
    if not runtime.agent_sessions.is_online(key):
        raise _refusal(status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=key)
    try:
        with CONFIG_WRITE_LOCK:
            runtime.desired_states.set_auto_update(
                key,
                module,
                request.is_auto_update,
                unnamed_want=_want_as_reported(runtime, key, module),
            )
            written = request.is_auto_update and auto_update_device(
                runtime, key, [module]
            )
    except OSError as error:
        raise _config_unwritable(error) from error
    if written:
        push_state(runtime, key)
    return _version_view(runtime, key, module, manifest)


@router.post("/component/set", response_model=DeviceModuleListView)
def set_module_components(
    request: ModuleComponentsRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> DeviceModuleListView:
    """Write one machine's choice of a module's components and push the state.

    A component checked is installed beside the others, and one unchecked is
    removed with its shortcut; the module's version and ``want`` stay.

    Args:
        request: The device, the module and the chosen component ids.
        runtime: The shared runtime.

    Returns:
        The modules afterwards.

    Raises:
        HTTPException: 404 ``device_unknown``, ``module_unknown``; 400
            ``components_empty`` for no component, ``component_unknown
            {component}`` for an id the machine's entry does not install,
            ``component_unsupported {component}`` for one the machine
            cannot install; 409 ``module_obsolete {module}`` for a module no
            longer supported, ``agent_offline``; 500 ``config_unwritable``.
    """
    key = _require_device(request.device_id).id
    module = request.module
    manifest = load_module_manifests().get(module)
    if manifest is None:
        raise _refusal(status.HTTP_404_NOT_FOUND, CODE_MODULE_UNKNOWN, name=module)
    _refuse_obsolete(manifest, module)
    require_no_conflict(runtime, key, module)
    platform = runtime.device_platform.get(key, {})
    _, entry = resolve_platform_entry(manifest, platform)
    if not request.components:
        raise _refusal(status.HTTP_400_BAD_REQUEST, CODE_COMPONENTS_EMPTY)
    offered = entry_components(manifest, entry)
    supported = supported_components(manifest, entry, platform)
    for component in request.components:
        if component not in offered:
            raise _refusal(
                status.HTTP_400_BAD_REQUEST, CODE_COMPONENT_UNKNOWN, component=component
            )
        if component not in supported:
            raise _refusal(
                status.HTTP_400_BAD_REQUEST,
                CODE_COMPONENT_UNSUPPORTED,
                component=component,
            )
    if not runtime.agent_sessions.is_online(key):
        raise _refusal(status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=key)
    try:
        runtime.desired_states.set_components(
            key,
            module,
            [name for name in offered if name in request.components],
            unnamed_want=_want_as_reported(runtime, key, module),
        )
    except OSError as error:
        raise _config_unwritable(error) from error
    push_state(runtime, key)
    return list_modules(request.device_id, runtime)


def _refuse_obsolete(manifest: dict, module: str) -> None:
    """Refuse a press that installs or updates a module no longer supported.

    Args:
        manifest: The module's manifest.
        module: The module the press names.

    Raises:
        HTTPException: 409 ``module_obsolete {module}``.
    """
    if is_obsolete(manifest):
        raise _refusal(status.HTTP_409_CONFLICT, CODE_MODULE_OBSOLETE, module=module)


def _want_as_reported(runtime: PanelRuntime, key: str, module: str) -> str:
    """The ``want`` a press that starts nothing writes on a module with none.

    Args:
        runtime: The shared runtime.
        key: The device.
        module: The module.

    Returns:
        The state the machine reports while it is ``installed``, ``stopped``
        or ``running``; else ``absent``.
    """
    state = module_status(runtime, key, module)["state"]
    if state in CHANNEL_MODULE_PRESENT_STATES:
        return state
    return CHANNEL_MODULE_STATE_ABSENT


def _version_view(
    runtime: PanelRuntime, key: str, module: str, manifest: dict
) -> ModuleVersionView:
    platform = runtime.device_platform.get(key, {})
    _, entry = resolve_platform_entry(manifest, platform)
    reported = module_status(runtime, key, module, manifest=manifest)
    versions = runtime.module_releases.versions(module, platform)
    tested = next((row["version"] for row in versions if row["is_tested"]), "")
    is_persons = is_persons_package(reported["details"])
    if is_persons:
        versions = persons_versions(reported["version"], tested)
    newest_run = _newest_run(runtime, key, module, manifest)
    return ModuleVersionView(
        installed=reported["version"],
        chosen=runtime.desired_states.version_of(key, module),
        tested=tested,
        newest=versions[0]["version"] if versions else tested,
        is_locked=is_locked(manifest, entry) or is_persons or is_obsolete(manifest),
        versions=[
            ModuleVersionEntryView(
                **row,
                is_older_than_run=is_older_than_run(
                    manifest, row["version"], newest_run
                ),
            )
            for row in versions
        ],
        is_data_forward_only=manifest.get("is_data_forward_only") is True,
        newest_run=newest_run,
        is_auto_update=is_auto_update(
            runtime.desired_states.modules(key).get(module), module
        ),
        read_at=runtime.module_releases.read_at(),
    )


def _tested_version(runtime: PanelRuntime, module: str, platform: dict) -> str:
    """The tested version of one module on one platform, as the feeds list it.

    Args:
        runtime: The shared runtime.
        module: The module.
        platform: The tuple the machine reported.

    Returns:
        The tested version; empty when nothing lists one.
    """
    versions = runtime.module_releases.versions(module, platform)
    return next((row["version"] for row in versions if row["is_tested"]), "")


def _newest_run(runtime: PanelRuntime, key: str, module: str, manifest: dict) -> str:
    """The newest version one module has run at on one machine.

    Args:
        runtime: The shared runtime.
        key: The device.
        module: The module.
        manifest: Its manifest.

    Returns:
        The newer of the row's ``newest_run`` and, on a row reading
        ``running``, its installed version; empty while neither names one.
    """
    return reported_newest_run(runtime.device_modules.get(key, {}).get(module) or {})


def is_older_than_run(manifest: dict, version: str, newest_run: str) -> bool:
    """Whether a version is one a module whose data moves forward only cannot go to.

    Args:
        manifest: The module's manifest.
        version: The version asked for.
        newest_run: The newest version the module has run at; empty for none.

    Returns:
        True on a module whose manifest says ``is_data_forward_only`` for a
        version older than ``newest_run``.
    """
    if manifest.get("is_data_forward_only") is not True:
        return False
    if not version or not newest_run:
        return False
    return release_parts(version) < release_parts(newest_run)


@router.post("/install", response_model=DeviceModuleListView)
def install_module(
    request: DeviceModuleRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> DeviceModuleListView:
    """Ask for one module's package on a device, and nothing configured.

    A command line program, which nothing starts, is asked ``running``: made
    ready for each enabled account.

    Args:
        request: The device and the module.
        runtime: The shared runtime.

    Returns:
        The modules after ``want: installed``, or ``running`` for a command
        line program, was written and pushed.

    Raises:
        HTTPException: 404 ``module_unknown`` for a module with no manifest,
            404 ``device_unknown`` for an id no device has, 400
            ``module_not_optional`` for a module the agent's own package
            carries, 409 ``no_platform_build`` when the manifest offers
            the device's platform nothing, 409 ``terms_not_accepted`` for
            VS Code on a machine whose terms the person has not accepted,
            409 ``agent_offline`` when the device has no socket, 400
            ``share_path_missing {name, path}`` or ``share_path_link {name,
            path}`` for the file share whose default account's folder is no
            real folder.

    Note:
        An install first wants each module the entry requires ``running``,
        and gives a container module its configuration and its gateway key
        where it has none. A module of the account layer gets the machine's
        default account enabled, first in its list, with its secrets.
        ComfyUI gets its token secret and its PyTorch build from the
        machine's last report where its file names none.
    """
    if request.module in command_line_program_names():
        return _set_want(runtime, request, CHANNEL_MODULE_STATE_RUNNING)
    return _set_want(runtime, request, CHANNEL_MODULE_STATE_INSTALLED)


@router.post("/start", response_model=DeviceModuleListView)
def start_module(
    request: DeviceModuleRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> DeviceModuleListView:
    """Ask for one module configured and running on a device.

    Args:
        request: The device and the module.
        runtime: The shared runtime.

    Returns:
        The modules after ``want: running`` was written and pushed.

    Raises:
        HTTPException: As :func:`install_module`, and 400
            ``module_not_service {module}`` for a command line program.
    """
    _refuse_program(request.module)
    return _set_want(runtime, request, CHANNEL_MODULE_STATE_RUNNING)


@router.post("/stop", response_model=DeviceModuleListView)
def stop_module(
    request: DeviceModuleRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> DeviceModuleListView:
    """Ask for one module configured and stopped on a device.

    Args:
        request: The device and the module.
        runtime: The shared runtime.

    Returns:
        The modules after ``want: stopped`` was written and pushed.

    Raises:
        HTTPException: As :func:`install_module`, and 400
            ``module_not_service {module}`` for a command line program.
    """
    _refuse_program(request.module)
    return _set_want(runtime, request, CHANNEL_MODULE_STATE_STOPPED)


def _refuse_program(module: str) -> None:
    """Refuse a Start or a Stop of a command line program, which has neither.

    Args:
        module: The module the press names.

    Raises:
        HTTPException: 400 ``module_not_service {module}``.
    """
    if module in command_line_program_names():
        raise _refusal(
            status.HTTP_400_BAD_REQUEST, CODE_MODULE_NOT_SERVICE, module=module
        )


@router.post("/uninstall", response_model=DeviceModuleListView)
def uninstall_module(
    request: ModuleUninstallRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> DeviceModuleListView:
    """Ask for one module off a device; the data paths ``delete`` names go with it, and the rest stays.

    Args:
        request: The device, the module and the ids of the data paths to
            delete; none keeps every one.
        runtime: The shared runtime.

    Returns:
        The modules after ``want: absent`` was written and pushed.

    Raises:
        HTTPException: As :func:`install_module`, 409 ``module_in_use
            {modules}`` while an installed module requires the module, and
            400 ``module_data_unknown {id}`` for an id the module's row does
            not report.

    Note:
        A container module's gateway key is voided, and an engine's models
        leave the context lengths.
    """
    reported = {
        path["id"]
        for path in module_status(
            runtime, _require_device(request.device_id).id, request.module
        )["data_paths"]
    }
    for path_id in request.delete:
        if path_id not in reported:
            raise _refusal(
                status.HTTP_400_BAD_REQUEST, CODE_MODULE_DATA_UNKNOWN, id=path_id
            )
    listed = _set_want(
        runtime, request, CHANNEL_MODULE_STATE_ABSENT, delete=list(request.delete)
    )
    end_device_shares(runtime, request.device_id, request.module)
    return listed


@router.post("/conflict/remove", response_model=DeviceModuleListView)
def remove_conflict(
    request: DeviceModuleRequest, runtime: PanelRuntime = Depends(get_runtime)
) -> DeviceModuleListView:
    """Ask the machine to remove the person's copy one module cannot run beside.

    A fresh conflict mark goes into the module's entry of the state, and the
    module is named there: a module ``modules.json`` does not name, or names
    settled, is written ``absent``, and a takeover ends. The agent removes
    the copy the way it came, then makes the module's ``want`` true.

    Args:
        request: The device and the module.
        runtime: The shared runtime.

    Returns:
        The modules after the mark was written and pushed; unchanged when
        the row names no conflict.

    Raises:
        HTTPException: 404 ``module_unknown``, ``device_unknown``; 409
            ``agent_offline``; 500 ``config_unwritable``.
    """
    module = request.module
    manifest = load_module_manifests().get(module)
    if manifest is None:
        raise _refusal(status.HTTP_404_NOT_FOUND, CODE_MODULE_UNKNOWN, name=module)
    key = _require_device(request.device_id).id
    if not runtime.agent_sessions.is_online(key):
        raise _refusal(status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=key)
    if module_status(runtime, key, module, manifest=manifest)["conflict"] is None:
        return list_modules(request.device_id, runtime)
    store = runtime.desired_states
    try:
        with CONFIG_WRITE_LOCK:
            if DEVICE_METHOD_AGENT not in manifest_methods(manifest):
                held = store.modules(key).get(module)
                if held is None or held.get("is_settled"):
                    store.set_want(key, module, CHANNEL_MODULE_STATE_ABSENT)
                store.end_takeover(key, module)
            DeviceRetryMarks().mark(key, module + DEVICE_CONFLICT_MARK_SUFFIX)
    except OSError as error:
        raise _config_unwritable(error) from error
    push_state(runtime, key)
    return list_modules(request.device_id, runtime)


@router.get("/journal", response_model=JournalView)
def module_journal(
    device_id: str,
    module: str,
    lines: int = Query(default=200, ge=1, le=WEB_JOURNAL_LINE_LIMIT),
    runtime: PanelRuntime = Depends(get_runtime),
) -> JournalView:
    """Read the tail of one module's units' journal on the device.

    Args:
        device_id: The device, from the query.
        module: The module name, from the query.
        lines: How many lines to keep.
        runtime: The shared runtime.

    Returns:
        The journal text, empty for a module that runs as no unit.

    Raises:
        HTTPException: 404 ``device_unknown`` or ``module_unknown``, 409
            ``agent_offline``, 502 with the agent's code.
    """
    if module not in load_module_manifests():
        raise _refusal(status.HTTP_404_NOT_FOUND, CODE_MODULE_UNKNOWN, name=module)
    context = device_context(runtime, module, device_id)
    info = run_command(runtime, context, CHANNEL_VERB_JOURNAL, {"lines": lines})
    text = str(info.get("output", "") or "")
    return JournalView(text="\n".join(text.splitlines()[-lines:]))


def module_router(
    module: str, *, view_model, build_view, import_config: "Callable | None" = None
) -> APIRouter:
    """The router one device-hosted module's block talks to.

    Args:
        module: The module name, which ends the path prefix.
        view_model: The per-device response model.
        build_view: Called with ``(runtime, context)``; returns the
            per-device view.
        import_config: Called with the ``details`` of the device's latest
            report; returns the configuration they amount to. None for a
            module that imports nothing, which then has no import route.

    Returns:
        A router carrying the per-device read, the push and the import,
        for the module's own routes to join.
    """
    router = APIRouter(
        prefix=f"/api/agent/module/{module}",
        tags=["module"],
        dependencies=[Depends(require_session), Depends(require_default_account)],
    )

    @router.get("", response_model=view_model)
    def read_device(device_id: str, runtime: PanelRuntime = Depends(get_runtime)):
        return build_view(runtime, device_context(runtime, module, device_id))

    @router.post("/apply", response_model=ApplyResult)
    def apply_device(
        request: DeviceRequest, runtime: PanelRuntime = Depends(get_runtime)
    ):
        context = device_context(runtime, module, request.device_id)
        require_online(context)
        require_no_conflict(runtime, context.key, module)
        record_apply(runtime, context)
        mark_retry(runtime, context.key, module)
        push_state(runtime, context.key)
        return ApplyResult(is_applied=True)

    if import_config is not None:

        @router.post("/import", response_model=view_model)
        def import_device(
            request: DeviceRequest, runtime: PanelRuntime = Depends(get_runtime)
        ):
            context = device_context(runtime, module, request.device_id)
            import_details(runtime, context, import_config)
            return build_view(runtime, context)

    return router


def import_details(
    runtime: PanelRuntime, context: DeviceModuleContext, import_config: Callable
) -> None:
    """Make what the machine reports the hub's configuration for it.

    Args:
        runtime: The shared runtime.
        context: The device, holding the details its agent last reported.
        import_config: Called with those details; returns the configuration,
            empty for a module that imports nothing, which then writes
            nothing.

    Raises:
        HTTPException: 409 ``module_configured`` when the hub already holds
            a configuration for the module on this device, 409
            ``agent_offline`` when the device has no socket.
    """
    if context.config:
        raise _refusal(
            status.HTTP_409_CONFLICT,
            CODE_MODULE_CONFIGURED,
            device_id=context.key,
            module=context.module,
        )
    require_online(context)
    config = dict(import_config(context.details))
    if not config:
        return
    write_module_config(runtime, context.key, context.module, config)
    context.config = dict(config)
    if context.want in CHANNEL_MODULE_CONFIGURED_WANTS:
        push_state(runtime, context.key)
    recompose_published(runtime, context.module)


def is_hosted(runtime: PanelRuntime, key: str, module: str) -> bool:
    """Whether the hub configures one module on one device."""
    return (
        runtime.desired_states.want_of(key, module) in CHANNEL_MODULE_CONFIGURED_WANTS
    )


def device_context(
    runtime: PanelRuntime, module: str, device_id: str
) -> DeviceModuleContext:
    """One device as a module's routes see it.

    Args:
        runtime: The shared runtime.
        module: The module name.
        device_id: The device id the request named.

    Returns:
        The context.

    Raises:
        HTTPException: 404 ``device_unknown`` when no managed device
            answers to the id.
    """
    device = DeviceRegistry().get(device_id)
    if device is None or not device.is_managed:
        raise _refusal(
            status.HTTP_404_NOT_FOUND, CODE_DEVICE_UNKNOWN, device_id=device_id
        )
    key = device.id
    context = DeviceModuleContext(
        key=key,
        device=device,
        module=module,
        config=runtime.desired_states.read(key, module),
        want=runtime.desired_states.want_of(key, module),
        is_online=runtime.agent_sessions.is_online(key),
        host=runtime.device_address.get(key, ""),
    )
    context.observe(runtime)
    return context


def module_status(
    runtime: PanelRuntime, key: str, module: str, *, manifest: "dict | None" = None
) -> dict:
    """Where one module stands on one device, as its agent last reported.

    Args:
        runtime: The shared runtime.
        key: The device.
        module: The module name.
        manifest: The module's manifest, when the caller holds it; None
            reads it when the report leaves the module out.

    Returns:
        ``{"state", "is_active", "version", "code", "params", "details",
        "task", "step", "conflict", "data_paths"}``, the details as the agent
        sent them and the
        version the one they name; the state is ``unknown`` until the agent
        has said, and ``absent`` for a ``container`` module a report from
        the device leaves out and nothing asks to have, since the agent
        observes one only once a state names it. The task is the module's
        last one: None before its
        first, and None for a task outside the protocol's shape. The step is
        the one the module's kept failure failed at, None without one. The
        conflict is the person's copy the row names, ``{name, version,
        source}``, None for none.
    """
    reported = runtime.device_modules.get(key, {}).get(module) or {}
    details = reported.get("details")
    details = details if isinstance(details, dict) else {}
    state = str(reported.get("state", "") or "")
    return {
        "state": state or _unreported_state(runtime, key, module, manifest),
        "is_active": bool(reported.get("is_active", False)),
        "version": str(reported.get("version") or details.get("version") or ""),
        "code": str(reported.get("code") or ""),
        "params": dict(reported.get("params") or {}),
        "details": dict(details),
        "task": reported_task(reported.get("task")),
        "step": reported_step(reported.get("step")),
        "conflict": reported_conflict(reported.get("conflict")),
        "data_paths": reported_data_paths(reported.get("data_paths")),
    }


def reported_data_paths(held: object) -> list:
    """A module row's ``data_paths`` as the panel's views take them. Pure.

    Args:
        held: What the row carries.

    Returns:
        ``{id, kind, path, account}`` each as text, ``size_bytes`` beside
        where the row names a whole number; an entry with no id is left
        out.
    """
    paths = []
    for entry in held if isinstance(held, list) else []:
        if not isinstance(entry, dict) or not str(entry.get("id") or ""):
            continue
        path = {field: str(entry.get(field) or "") for field in DATA_PATH_FIELDS}
        size = entry.get("size_bytes")
        if isinstance(size, int) and not isinstance(size, bool) and size >= 0:
            path["size_bytes"] = size
        paths.append(path)
    return paths


def reported_conflict(held: object) -> "dict | None":
    """A module row's ``conflict`` as the panel's views take it. Pure.

    Args:
        held: What the row carries.

    Returns:
        ``{name, version, source}`` as text; None for none, or for one
        that names no program.
    """
    if not isinstance(held, dict) or not str(held.get("name") or ""):
        return None
    return {field: str(held.get(field) or "")[:200] for field in CONFLICT_FIELDS}


def require_no_conflict(runtime: PanelRuntime, key: str, module: str) -> None:
    """Refuse a press on a module while its machine reports a person's copy beside it.

    Args:
        runtime: The shared runtime.
        key: The device.
        module: The module.

    Raises:
        HTTPException: 409 ``module_conflict {module}``.
    """
    if module_status(runtime, key, module)["conflict"] is not None:
        raise _refusal(status.HTTP_409_CONFLICT, CODE_MODULE_CONFLICT, module=module)


def reported_step(step: object) -> "dict | None":
    """A module row's ``step`` as the panel's views take it.

    Args:
        step: The row's ``step`` as the agent sent it.

    Returns:
        ``{name, params, index, count}``; None for a row with no step and
        for one whose step does not have that shape.
    """
    if not isinstance(step, dict):
        return None
    try:
        return ChannelModuleFailedStep.model_validate(step).model_dump()
    except ValidationError:
        return None


def reported_task(task: object) -> "dict | None":
    """A module row's ``task`` as the panel's views take it.

    Args:
        task: The row's ``task`` as the agent sent it.

    Returns:
        ``{steps, index, wait, is_running}``, an empty ``wait`` read as an
        empty code; None for a row with no task and for one whose task does
        not have that shape.
    """
    if not isinstance(task, dict):
        return None
    try:
        return ChannelModuleTask.model_validate(task).model_dump()
    except ValidationError:
        return None


def podman_memory_need(runtime: PanelRuntime, key: str) -> PodmanMemoryNeedView | None:
    """The memory to advise for one machine's Podman machine.

    Args:
        runtime: The shared runtime.
        key: The device.

    Returns:
        The container modules' need beside the Podman machine's memory, on
        Windows and macOS while the need passes it; None otherwise.
    """
    stored = runtime.desired_states.read(key, DEVICE_PODMAN_MODULE).get(
        DEVICE_PODMAN_MACHINE_KEY
    )
    reported = module_status(runtime, key, DEVICE_PODMAN_MODULE)["details"].get(
        DEVICE_PODMAN_MACHINE_KEY
    )
    need = memory_need(
        runtime.desired_states.modules(key),
        os_name=str(runtime.device_platform.get(key, {}).get("os", "") or ""),
        stored=stored if isinstance(stored, dict) else {},
        reported=reported if isinstance(reported, dict) else {},
        account=runtime.desired_states.default_account(key),
    )
    return PodmanMemoryNeedView(**need) if need is not None else None


def panel_details(details: dict) -> dict:
    """A report's ``details`` as a route hands them to the panel.

    Args:
        details: What the agent last reported for one module.

    Returns:
        A copy in which each container's ``environment`` holds the
        variables' names alone, never their values.
    """
    containers = details.get("containers")
    if not isinstance(containers, list):
        return dict(details)
    return {
        **details,
        "containers": [_with_environment_names(entry) for entry in containers],
    }


def module_task_id(runtime: PanelRuntime, key: str, module: str) -> str:
    """The newest hub task with the lines of one module's task.

    Args:
        runtime: The shared runtime, which holds the tasks.
        key: The device.
        module: The module name.

    Returns:
        The task id, running or finished, or empty when the agent has
        opened no ``log`` stream for it since the panel started.
    """
    label = module_task_label(key, module)
    for stream in reversed(runtime.tasks.streams()):
        if stream.label == label:
            return stream.id
    return ""


def account_home(runtime: PanelRuntime, key: str, account: str) -> str:
    """An account's home as the machine last reported it; empty when it named none.

    Args:
        runtime: The shared runtime.
        key: The device.
        account: The account.

    Returns:
        The home folder.
    """
    details = runtime.account_details(key).get(account) or {}
    return str(details.get("home", "") or "")


def require_share_folder(runtime: PanelRuntime, key: str, *, name: str, path: str):
    """Ask the machine at once whether a share's folder is a real folder.

    The file share's ``folder`` verb reads it as whoever owns the path's
    place, and nothing is written or pushed before it answers.

    Args:
        runtime: The shared runtime.
        key: The device.
        name: The share's name: the folder share's, or the account's for a
            Home share.
        path: The folder.

    Raises:
        HTTPException: 409 ``agent_offline``; 400 ``share_path_missing
            {name, path}`` or ``share_path_link {name, path}``; 400 with the
            agent's own code otherwise; 502 when the stream is refused.
    """
    try:
        ask_machine(
            runtime,
            key,
            {"module": DEVICE_SAMBA_MODULE, "verb": CHANNEL_VERB_FOLDER, "path": path},
            fallback_code=CODE_COMMAND_FAILED,
        )
    except HTTPException as error:
        detail = error.detail if isinstance(error.detail, dict) else {}
        if detail.get("code") in SHARE_FOLDER_CODES:
            raise _refusal(
                status.HTTP_400_BAD_REQUEST, detail["code"], name=name, path=path
            ) from error
        raise


def ask_machine(
    runtime: PanelRuntime, key: str, command: dict, *, fallback_code: str
) -> None:
    """Run one verb on the machine, a refusal raised with the agent's code.

    Args:
        runtime: The shared runtime.
        key: The device.
        command: The command stream's arguments.
        fallback_code: The code of a failure that names none.

    Raises:
        HTTPException: 409 ``agent_offline``; 502 when the stream is refused;
            400 with the agent's code.
    """
    if not runtime.agent_sessions.is_online(key):
        raise _refusal(status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=key)
    try:
        verdict = runtime.agent_sessions.run_stream_from_thread(
            key,
            CHANNEL_STREAM_COMMAND,
            command,
            timeout=DEVICE_MODULE_VALIDATE_TIMEOUT_S,
        )
    except AgentOfflineError:
        raise _refusal(status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=key)
    except StreamRefusedError as error:
        raise _refusal(status.HTTP_502_BAD_GATEWAY, error.code, **error.params)
    params = dict(verdict.get("params") or {})
    if verdict.get("code") or int(params.get("exit_code", 1) or 0) != 0:
        for name in ("exit_code", "output", "result"):
            params.pop(name, None)
        raise _refusal(
            status.HTTP_400_BAD_REQUEST,
            str(verdict.get("code") or fallback_code),
            **params,
        )


def require_online(context: DeviceModuleContext) -> None:
    """Refuse a device whose agent holds no socket.

    Args:
        context: The device.

    Raises:
        HTTPException: 409 ``agent_offline``.
    """
    if not context.is_online:
        raise _refusal(
            status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=context.key
        )


def store_config(
    runtime: PanelRuntime,
    context: DeviceModuleContext,
    config: dict,
):
    """Check a configuration on the agent, store it, and push it.

    The agent checks the module's section as the pushed state will carry it,
    composed from the file by the same step.

    Args:
        runtime: The shared runtime.
        context: The device.
        config: What the module's file holds afterwards.

    Raises:
        HTTPException: 409 ``agent_offline`` when the device has no socket,
            400 with the agent's own code when it refuses the
            configuration, 502 when the agent could not be asked, 500
            ``config_unwritable`` when the configuration cannot be written,
            409 ``module_conflict {module}`` while the machine reports a
            person's copy beside the module.
    """
    require_no_conflict(runtime, context.key, context.module)
    validate_config(runtime, context, config)
    written = dict(config)
    write_module_config(runtime, context.key, context.module, written)
    context.config = written
    record_apply(runtime, context)
    push_state(runtime, context.key)
    recompose_published(runtime, context.module)


def validate_config(
    runtime: PanelRuntime, context: DeviceModuleContext, config: dict
) -> None:
    """Ask the agent whether the module's section holds together.

    The agent checks the section as the pushed state would carry it,
    composed from ``config`` by the same step.

    Args:
        runtime: The shared runtime.
        context: The device and the module.
        config: What the module's file would hold.

    Raises:
        HTTPException: 409 ``agent_offline`` when the device has no socket,
            400 with the agent's own code when it refuses the
            configuration, 502 when the agent could not be asked.
    """
    require_online(context)
    try:
        verdict = runtime.agent_sessions.run_stream_from_thread(
            context.key,
            CHANNEL_STREAM_COMMAND,
            {
                "module": context.module,
                "verb": CHANNEL_VERB_VALIDATE,
                "config": runtime.module_agent_config(
                    context.key, context.module, config
                ),
            },
            timeout=DEVICE_MODULE_VALIDATE_TIMEOUT_S,
        )
    except AgentOfflineError:
        raise _refusal(
            status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=context.key
        )
    except StreamRefusedError as error:
        raise _refusal(status.HTTP_502_BAD_GATEWAY, error.code, **error.params)
    params = dict(verdict.get("params") or {})
    if verdict.get("code") or int(params.get("exit_code", 1) or 0) != 0:
        for name in ("exit_code", "output", "result"):
            params.pop(name, None)
        raise _refusal(
            status.HTTP_400_BAD_REQUEST,
            str(verdict.get("code") or "config_invalid"),
            **params,
        )


def write_module_config(
    runtime: PanelRuntime, key: str, module: str, config: dict
) -> None:
    """Write one module's configuration for one device under ``config/``.

    Args:
        runtime: The shared runtime.
        key: The device.
        module: The module name.
        config: What its file holds afterwards.

    Raises:
        HTTPException: 500 ``config_unwritable {detail}`` when the device's
            directory cannot be written.
    """
    try:
        runtime.desired_states.write(key, module, config)
    except OSError as error:
        raise _config_unwritable(error) from error


def record_apply(runtime: PanelRuntime, context: DeviceModuleContext) -> None:
    """Write what an apply of a module's configuration records, ahead of its push.

    The apply ends the module's takeover. On a module with no ``want`` that
    reads ``running`` it writes ``want: running``: the ``want`` records what
    already runs and starts nothing. A container module then gets what its
    containers are composed from, as at a **Start**. A module the agent
    carries writes nothing.

    Args:
        runtime: The shared runtime.
        context: The device and the module.

    Raises:
        HTTPException: 500 ``config_unwritable`` when the ``want`` or the
            mark cannot be written.
    """
    key = context.key
    module = context.module
    if module in DEVICE_AGENT_MODULES:
        return
    manifest = load_module_manifests().get(module) or {}
    minted = ""
    try:
        with CONFIG_WRITE_LOCK:
            runtime.desired_states.end_takeover(key, module)
            state = module_status(runtime, key, module)["state"]
            if (
                runtime.desired_states.want_of(key, module)
                or state != CHANNEL_MODULE_STATE_RUNNING
            ):
                return
            if DEVICE_METHOD_CONTAINER in manifest_methods(manifest):
                minted = _prepare_container_module(runtime, key, module)
            runtime.desired_states.set_want(key, module, CHANNEL_MODULE_STATE_RUNNING)
    except OSError as error:
        raise _config_unwritable(error) from error
    context.want = CHANNEL_MODULE_STATE_RUNNING
    if minted:
        apply_keys(new_key=minted)
    recompose_published(runtime, module)


def require_terms(runtime: PanelRuntime, key: str, module: str) -> None:
    """Refuse VS Code on a machine whose terms the person has not accepted.

    Args:
        runtime: The shared runtime.
        key: The device.
        module: The module name; every module but VS Code passes.

    Raises:
        HTTPException: 409 ``terms_not_accepted`` when the module is VS Code
            and its file holds no acceptance.
    """
    if module != DEVICE_VSCODE_MODULE:
        return
    if not runtime.desired_states.read(key, module).get(DEVICE_VSCODE_TERMS_KEY):
        raise _refusal(status.HTTP_409_CONFLICT, CODE_TERMS_NOT_ACCEPTED, module=module)


def push_state(runtime: PanelRuntime, key: str) -> None:
    """Hand one device the state it should hold now.

    Args:
        runtime: The shared runtime.
        key: The device.

    Raises:
        HTTPException: 409 ``agent_offline`` when it has no socket, 502
            when the socket did not take the state in time.
    """
    try:
        runtime.push_desired_state(key)
    except AgentOfflineError:
        raise _refusal(status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=key)
    except StreamRefusedError as error:
        raise _refusal(status.HTTP_502_BAD_GATEWAY, error.code, **error.params)


def run_command(
    runtime: PanelRuntime, context: DeviceModuleContext, verb: str, args: dict
) -> dict:
    """Run one of the module's verbs on the device and wait for its close.

    The agent reports at once after a command that took, and the context
    is read again from that report, so a view answered after this call
    shows the machine as the command left it. A verb that reads waits for
    no report.

    Args:
        runtime: The shared runtime.
        context: The device.
        verb: The verb, spelled without the module's name.
        args: What the verb takes.

    Returns:
        The close's ``params``, ``{"exit_code"}`` with ``result`` beside it
        for a verb that reads, and ``output``: the command's ``data`` lines
        joined in order.

    Raises:
        HTTPException: 409 ``agent_offline`` when the device has no socket,
            502 with the agent's code when the command failed or could not
            be asked.
    """
    require_online(context)
    serial = runtime.agent_sessions.report_serial_of(context.key)
    lines: list = []
    try:
        info = runtime.agent_sessions.run_stream_from_thread(
            context.key,
            CHANNEL_STREAM_COMMAND,
            {"module": context.module, "verb": verb, **args},
            on_chunk=lines.append,
            timeout=DEVICE_MODULE_COMMAND_TIMEOUT_S,
        )
    except AgentOfflineError:
        raise _refusal(
            status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=context.key
        )
    except StreamRefusedError as error:
        raise _refusal(status.HTTP_502_BAD_GATEWAY, error.code, **error.params)
    params = dict(info.get("params") or {})
    params["output"] = b"".join(lines).decode("utf-8", errors="replace")
    if info.get("code") or int(params.get("exit_code", 1) or 0) != 0:
        output = params.pop("output").strip()
        params.pop("exit_code", None)
        params.pop("result", None)
        if output and "detail" not in params:
            params["detail"] = output[-500:]
        raise _refusal(
            status.HTTP_502_BAD_GATEWAY,
            str(info.get("code") or CODE_COMMAND_FAILED),
            **params,
        )
    if verb in CHANNEL_READ_VERBS:
        return params
    runtime.agent_sessions.wait_for_report_from_thread(
        context.key, serial, DEVICE_MODULE_REPORT_WAIT_S
    )
    context.observe(runtime)
    return params


def _set_want(
    runtime: PanelRuntime,
    request: DeviceModuleRequest,
    want: str,
    *,
    delete: "list | None" = None,
) -> DeviceModuleListView:
    """Write one module's ``want`` on one device, push it, and answer the list.

    On a module whose last report is ``failed`` or ``install_failed``, or a
    steady state other than the ``want`` written, the press also puts a
    fresh retry mark into the state, so the agent applies the module again.
    An install or a start first wants each module the entry requires
    ``running``, with the same mark, and gives a container module its
    configuration and its gateway key where it has none, and ComfyUI its
    token secret and its PyTorch build; a container module's uninstall
    voids the key. An install or a start of a module of
    the account layer enables the machine's default account in the module's
    file in the same hold of the lock, the file share's folder of it read
    first. An install or a start writes the newest listed version as the
    machine's choice where the module's automatic update moves it.

    Args:
        runtime: The shared runtime.
        request: The device and the module.
        want: What the device is to make of the module.
        delete: The data paths an uninstall deletes, kept beside ``want``;
            empty keeps every one, and None leaves what is stored.

    Returns:
        The modules after the write and the push.

    Raises:
        HTTPException: 404 ``module_unknown`` for a module with no manifest,
            404 ``device_unknown`` for an id no device has, 400
            ``module_not_optional`` for a module the agent carries, 409
            ``no_platform_build {module}`` when the manifest offers the
            device's platform nothing or a module it requires has no entry
            there, 409 ``terms_not_accepted`` when installing or starting
            VS Code on a machine whose terms are not accepted, 409
            ``module_in_use {modules}`` when uninstalling a module an
            installed module requires, 409 ``module_obsolete {module}`` when
            installing a module no longer supported, or starting one the
            machine does not report installed, 409 ``module_conflict
            {module}`` while the machine reports a person's copy beside the
            module, 409 ``agent_offline`` when the device has no socket, 502
            when the socket did not take the state in time.
    """
    manifests = load_module_manifests()
    manifest = manifests.get(request.module)
    module = request.module
    if manifest is None:
        raise _refusal(status.HTTP_404_NOT_FOUND, CODE_MODULE_UNKNOWN, name=module)
    if DEVICE_METHOD_AGENT in manifest_methods(manifest):
        raise _refusal(
            status.HTTP_400_BAD_REQUEST, CODE_MODULE_NOT_OPTIONAL, name=module
        )
    key = _require_device(request.device_id).id
    require_no_conflict(runtime, key, module)
    platform = runtime.device_platform.get(key, {})
    _, entry = resolve_platform_entry(manifest, platform)
    if entry is None and platform:
        raise _refusal(status.HTTP_409_CONFLICT, CODE_NO_PLATFORM_BUILD, module=module)
    is_present = want in (CHANNEL_MODULE_STATE_INSTALLED, CHANNEL_MODULE_STATE_RUNNING)
    if is_present and is_obsolete(manifest):
        state = module_status(runtime, key, module, manifest=manifest)["state"]
        if want == CHANNEL_MODULE_STATE_INSTALLED or (
            state not in CHANNEL_MODULE_PRESENT_STATES
        ):
            _refuse_obsolete(manifest, module)
    if is_present and module_components(manifest):
        if not supported_components(manifest, entry, platform):
            raise _refusal(
                status.HTTP_409_CONFLICT, CODE_NO_PLATFORM_BUILD, module=module
            )
    if is_present:
        require_terms(runtime, key, module)
        missing = missing_requirement(manifests, entry, platform)
        if missing:
            raise _refusal(
                status.HTTP_409_CONFLICT, CODE_NO_PLATFORM_BUILD, module=missing
            )
    if want == CHANNEL_MODULE_STATE_ABSENT:
        _refuse_in_use(runtime, key, module, manifests)
    if not runtime.agent_sessions.is_online(key):
        raise _refusal(status.HTTP_409_CONFLICT, CODE_AGENT_OFFLINE, device_id=key)
    is_container = DEVICE_METHOD_CONTAINER in manifest_methods(manifest)
    required = entry_requires(entry) if is_present else []
    is_retried = _is_retried(runtime, key, module, want)
    is_default_enabled = is_present and module in account_layer_names()
    if is_default_enabled and module == DEVICE_SAMBA_MODULE:
        _require_default_share_folder(runtime, key)
    minted = ""
    try:
        if is_container and want == CHANNEL_MODULE_STATE_ABSENT:
            if module in gateway_module_names():
                revoke_module_key(runtime.desired_states, key, module)
        if module in gateway_instance_names() and want == CHANNEL_MODULE_STATE_ABSENT:
            revoke_instance_keys(runtime.desired_states, key, module)
        # The default account, the wants, their marks and the module's file
        # in one hold of the lock, so no state is composed between them.
        with CONFIG_WRITE_LOCK:
            if is_default_enabled:
                runtime.desired_states.enable_default(key, module)
            _want_required_running(runtime, key, required)
            if is_container and is_present:
                minted = _prepare_container_module(runtime, key, module)
            if module == DEVICE_COMFYUI_MODULE and is_present:
                comfyui.ensure_config(
                    runtime.desired_states,
                    key,
                    platform,
                    machine_gpus(runtime.device_metrics.get(key)),
                )
            if module in engine_module_names() and is_present:
                ensure_engine_key(runtime.desired_states, key, module)
            runtime.desired_states.set_want(key, module, want)
            if delete is not None:
                runtime.desired_states.set_delete(key, module, delete)
            if is_present:
                auto_update_device(runtime, key, [module])
            if is_retried:
                DeviceRetryMarks().mark(key, module)
        if module in gateway_instance_names() and is_present:
            device = DeviceRegistry().get(key)
            settle_instance_keys(
                runtime.desired_states, key, module, device.name if device else ""
            )
    except OSError as error:
        raise _config_unwritable(error) from error
    if minted:
        apply_keys(new_key=minted)
    push_state(runtime, key)
    recompose_published(runtime, module)
    return list_modules(request.device_id, runtime)


def machine_gpus(metrics: "dict | None") -> list:
    """The GPUs a machine's last report names. Pure.

    Args:
        metrics: ``machine.metrics`` as last reported; None before a report.

    Returns:
        Each card's reading, in the report's order.
    """
    held = metrics.get("gpus") if isinstance(metrics, dict) else None
    return [gpu for gpu in held or [] if isinstance(gpu, dict)]


def _require_default_share_folder(runtime: PanelRuntime, key: str) -> None:
    """Ask the machine whether the default account's Home share folder is a real folder, ahead of the file share's install or start.

    The folder is the default's share path, else its home as the machine
    reported it; a default the file share already enables, and one with
    neither, is not asked.

    Raises:
        HTTPException: As :func:`require_share_folder` says, ``name`` the
            account.
    """
    store = runtime.desired_states
    default = store.default_account(key)
    if not default or default in store.enabled_accounts(key, DEVICE_SAMBA_MODULE):
        return
    row = next(
        (held for held in store.available_accounts(key) if held.account == default),
        None,
    )
    folder = (row.share_path if row else "") or account_home(runtime, key, default)
    if folder:
        require_share_folder(runtime, key, name=default, path=folder)


def _want_required_running(runtime: PanelRuntime, key: str, required: list) -> None:
    """Want each required module running ahead of the module's install or start.

    The want ends each required module's takeover, and one that reads
    anything but its new ``want`` takes a retry mark, as a press of its own
    **Start** would. Call under ``CONFIG_WRITE_LOCK``.

    Args:
        runtime: The shared runtime.
        key: The device.
        required: The modules the module's entry requires.

    Raises:
        OSError: When a want or a mark cannot be written.
    """
    store = runtime.desired_states
    for name in required:
        is_retried = _is_retried(runtime, key, name, CHANNEL_MODULE_STATE_RUNNING)
        store.set_want(key, name, CHANNEL_MODULE_STATE_RUNNING)
        if is_retried:
            DeviceRetryMarks().mark(key, name)


def _prepare_container_module(runtime: PanelRuntime, key: str, module: str) -> str:
    """Give a container module what its containers are composed from, ahead of its install or start.

    Hermes WebUI, Ayakaleaf and AstrBot get the secrets their files hold none of,
    and a module that uses the AI gateway its own key while its row on the
    default account has it use the gateway. A locked vault leaves a
    secret or the key for a later press.

    Args:
        runtime: The shared runtime.
        key: The device.
        module: The container module.

    Returns:
        The gateway key minted now, for the caller to hand the gateway;
        empty when none was.

    Raises:
        OSError: When the module's file cannot be written.
    """
    store = runtime.desired_states
    ensure_config = {
        DEVICE_HERMES_WEBUI_MODULE: hermes_webui.ensure_config,
        DEVICE_AYAKALEAF_MODULE: ayakaleaf.ensure_config,
        DEVICE_ASTRBOT_MODULE: astrbot.ensure_config,
    }.get(module)
    if ensure_config is not None:
        try:
            ensure_config(store, key)
        except VaultLockedError:
            pass
    if module not in gateway_module_names() or not store.is_gateway_used(key, module):
        return ""
    device = DeviceRegistry().get(key)
    return mint_module_key(store, key, module, device.name if device else "")


def _refuse_in_use(
    runtime: PanelRuntime, key: str, module: str, manifests: dict
) -> None:
    """Refuse a module's uninstall while an installed module requires it.

    Args:
        runtime: The shared runtime.
        key: The device.
        module: The module being uninstalled.
        manifests: The module manifests.

    Raises:
        HTTPException: 409 ``module_in_use {modules}``, ``modules`` the
            modules ``modules.json`` names with a ``want`` other than
            ``absent`` whose entry for the machine requires ``module``, in
            the file's order.
    """
    platform = runtime.device_platform.get(key, {})
    users = []
    for name, held in runtime.desired_states.modules(key).items():
        if name == module or held["want"] == CHANNEL_MODULE_STATE_ABSENT:
            continue
        _, entry = resolve_platform_entry(manifests.get(name) or {}, platform)
        if module in entry_requires(entry):
            users.append(name)
    if users:
        raise _refusal(status.HTTP_409_CONFLICT, CODE_MODULE_IN_USE, modules=users)


def mark_retry(runtime: PanelRuntime, key: str, name: str) -> bool:
    """Put a fresh retry mark on one module whose last report is ``failed``
    or ``install_failed``, or a steady state other than its ``want``.

    Args:
        runtime: The shared runtime.
        key: The device.
        name: The module.

    Returns:
        Whether a mark was put; a module that did not fail and reads its
        ``want`` takes none.

    Raises:
        HTTPException: 500 ``config_unwritable`` when the mark cannot be
            written.
    """
    if not _is_retried(runtime, key, name, _want_of(runtime, key, name)):
        return False
    try:
        DeviceRetryMarks().mark(key, name)
    except OSError as error:
        raise _config_unwritable(error) from error
    return True


def _is_retried(runtime: PanelRuntime, key: str, module: str, want: str) -> bool:
    """Whether a press on one module asks the machine to apply it again.

    Args:
        runtime: The shared runtime.
        key: The device.
        module: The module.
        want: The module's ``want`` after the press.

    Returns:
        True when the machine last reported the module ``failed`` or
        ``install_failed``, or ``absent``, ``installed``, ``stopped`` or
        ``running`` other than ``want``.
    """
    state = module_status(runtime, key, module)["state"]
    if state in CHANNEL_MODULE_RETRIED_STATES:
        return True
    return bool(want) and state in CHANNEL_MODULE_WANTS and state != want


def _unreported_state(
    runtime: PanelRuntime, key: str, module: str, manifest: "dict | None"
) -> str:
    """The state of a module the device's report leaves out: ``absent`` for a
    ``container`` module nothing asks to have once the device has reported,
    else ``unknown``."""
    if key not in runtime.device_modules:
        return STATE_UNKNOWN
    if _want_of(runtime, key, module) not in ("", CHANNEL_MODULE_STATE_ABSENT):
        return STATE_UNKNOWN
    if manifest is None:
        manifest = load_module_manifests().get(module) or {}
    if DEVICE_METHOD_CONTAINER in manifest_methods(manifest):
        return CHANNEL_MODULE_STATE_ABSENT
    return STATE_UNKNOWN


def _with_environment_names(container):
    """One reported container with its environment as the variables' names."""
    if not isinstance(container, dict):
        return container
    environment = container.get("environment")
    if not isinstance(environment, list):
        return dict(container)
    return {
        **container,
        "environment": [str(line).split("=", 1)[0] for line in environment],
    }


def _want_of(runtime: PanelRuntime, key: str, module: str) -> str:
    """The ``want`` the state sends for one module of one device."""
    if module in DEVICE_AGENT_MODULES:
        return runtime.desired_states.agent_module_want(key, module)
    return runtime.desired_states.want_of(key, module)


def _require_device(device_id: str) -> ManagedDevice:
    """The device an id names, managed or not.

    Args:
        device_id: A stored id or a ``scan:<mac>`` id.

    Returns:
        The device.

    Raises:
        HTTPException: 404 ``device_unknown`` when no device has the id.
    """
    device = DeviceRegistry().get(device_id)
    if device is None:
        raise _refusal(
            status.HTTP_404_NOT_FOUND, CODE_DEVICE_UNKNOWN, device_id=device_id
        )
    return device


def recompose_published(runtime: PanelRuntime, module: str) -> None:
    """Say the published list may read differently, for the modules it reads.

    Args:
        runtime: The shared runtime.
        module: The module whose desired state was written.
    """
    if module in SERVICES_PUBLISHED_MODULES:
        runtime.published_services.schedule_refresh()


def _config_unwritable(error: OSError) -> HTTPException:
    """The refusal for a device's configuration the hub could not write."""
    return _refusal(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        CODE_CONFIG_UNWRITABLE,
        detail=str(error)[:200],
    )


def _refusal(status_code: int, code: str, **params) -> HTTPException:
    return HTTPException(
        status_code=status_code, detail={"code": code, "params": dict(params)}
    )
