"""A module's automatic update: the newest listed version, chosen with no press.

While a module's switch is on, the hub writes the newest version the feeds
list for a machine's platform as that machine's chosen ``version``, where it
is newer than the version the machine reports and the one its state names
(module_install.md, "Module versions"). ``modules.json`` keeps the switch as
``is_auto_update``; where it names none, the switch is on for a module of
the catalog category ``ai_agent``. A module with no version list, an obsolete one, one asked
``absent``, one whose task runs and one the hub took over are left as they
are, and no version older than the one the machine runs is ever written.
"""

from neutrino_hub.modules.channel.constants import (
    CHANNEL_MODULE_PRESENT_STATES,
    CHANNEL_MODULE_STATE_ABSENT,
    CHANNEL_MODULE_STATE_INSTALLING,
    CHANNEL_MODULE_STATE_UNINSTALLING,
)
from neutrino_hub.modules.devices.catalog import module_category
from neutrino_hub.modules.devices.constants import (
    DEVICE_AUTO_UPDATE_CATEGORY,
    DEVICE_AUTO_UPDATE_KEY,
    DEVICE_TAKEN_OVER_KEY,
)
from neutrino_hub.modules.devices.manifests import (
    is_obsolete,
    load_module_manifests,
    release_parts,
    resolve_platform_entry,
)
from neutrino_hub.modules.devices.module_releases import (
    is_locked,
    is_persons_package,
    reported_newest_run,
)
from neutrino_hub.utils.json_file import CONFIG_WRITE_LOCK

# The states a module reads while its task installs or removes it.
BUSY_STATES = (CHANNEL_MODULE_STATE_INSTALLING, CHANNEL_MODULE_STATE_UNINSTALLING)


def is_auto_update(held: "dict | None", module: str) -> bool:
    """Whether one module's automatic update is on for one machine.

    Args:
        held: The module's entry in the machine's ``modules.json``; None
            where the file names none.
        module: The module.

    Returns:
        The entry's ``is_auto_update``; where it names none, True for a
        module of the catalog category ``ai_agent``.
    """
    stored = (held or {}).get(DEVICE_AUTO_UPDATE_KEY)
    if isinstance(stored, bool):
        return stored
    return module_category(module) == DEVICE_AUTO_UPDATE_CATEGORY


def is_update_due(
    module: str,
    manifest: dict,
    entry: "dict | None",
    held: "dict | None",
    row: dict,
) -> bool:
    """Whether one module's automatic update may write its version on one machine now.

    Args:
        module: The module.
        manifest: Its manifest.
        entry: Its entry for the machine's platform; None for none.
        held: Its entry in ``modules.json``; None where the file names none.
        row: Its row in the machine's last report; empty before one.

    Returns:
        True while the version is not locked and is not a person's, the
        module is not obsolete, no task
        runs, the takeover mark does not stand, the ``want`` is other than
        ``absent``, or, with no ``want``, the machine reports the module
        ``installed``, ``stopped`` or ``running``, and the switch is on.
    """
    if is_locked(manifest, entry) or is_persons_package(_details(row)):
        return False
    if is_obsolete(manifest):
        return False
    task = row.get("task")
    if isinstance(task, dict) and task.get("is_running") is True:
        return False
    state = str(row.get("state", "") or "")
    if state in BUSY_STATES:
        return False
    if held is None and state not in CHANNEL_MODULE_PRESENT_STATES:
        return False
    if held is not None and (
        held.get(DEVICE_TAKEN_OVER_KEY)
        or held.get("want") == CHANNEL_MODULE_STATE_ABSENT
    ):
        return False
    return is_auto_update(held, module)


def newer_version(versions: list, held: "dict | None", row: dict) -> str:
    """The newest listed version, where it moves one module forward on one machine. Pure.

    Args:
        versions: ``[{version, is_tested, ...}]`` newest first, as the feeds
            list them for the machine's platform.
        held: The module's entry in ``modules.json``; None where the file
            names none.
        row: The module's row in the machine's last report; empty before one.

    Returns:
        The newest version where it is newer than the one the machine
        reports, the one its state names, the chosen one or the tested one
        while it chose none, and the newest run; empty otherwise.
    """
    if not versions:
        return ""
    newest = str(versions[0].get("version", "") or "")
    tested = next((str(item["version"]) for item in versions if item["is_tested"]), "")
    named = str((held or {}).get("version", "") or "") or tested
    installed = str(row.get("version") or _details(row).get("version") or "")
    floors = [
        version for version in (named, installed, reported_newest_run(row)) if version
    ]
    if not newest or any(
        release_parts(newest) <= release_parts(floor) for floor in floors
    ):
        return ""
    return newest


def auto_update_machine(
    *, store, releases, key: str, platform: dict, rows: dict, names=None
) -> list:
    """Write the newest listed version of each module of one machine whose automatic update moves it.

    Args:
        store: The :class:`DesiredStateStore` the machine's files are in.
        releases: The :class:`ModuleReleaseStore` the feeds were read into.
        key: The device.
        platform: The tuple the machine reported.
        rows: Module to its row in the machine's last report.
        names: The modules to check; None checks every module with a
            manifest.

    Returns:
        The modules whose ``version`` was written, in name order.

    Raises:
        OSError: When ``modules.json`` cannot be written.
    """
    manifests = load_module_manifests()
    written = []
    with CONFIG_WRITE_LOCK:
        wanted = store.modules(key)
        for name in sorted(manifests if names is None else names):
            manifest = manifests.get(name)
            if manifest is None:
                continue
            _, entry = resolve_platform_entry(manifest, platform)
            held = wanted.get(name)
            row = rows.get(name) or {}
            if not is_update_due(name, manifest, entry, held, row):
                continue
            version = newer_version(releases.versions(name, platform), held, row)
            if not version:
                continue
            store.set_version(
                key, name, version, unnamed_want=str(row.get("state", "") or "")
            )
            written.append(name)
    return written


def auto_update_device(runtime, key: str, names=None) -> list:
    """Write the newest listed version of each module of one device whose automatic update moves it.

    Args:
        runtime: The shared runtime: its desired states, the feeds as last
            read, and each device's platform and last module rows.
        key: The device.
        names: The modules to check; None checks every module with a
            manifest.

    Returns:
        The modules whose ``version`` was written, in name order.

    Raises:
        OSError: When ``modules.json`` cannot be written.
    """
    return auto_update_machine(
        store=runtime.desired_states,
        releases=runtime.module_releases,
        key=key,
        platform=runtime.device_platform.get(key, {}),
        rows=runtime.device_modules.get(key, {}),
        names=names,
    )


def _details(row: dict) -> dict:
    details = row.get("details")
    return details if isinstance(details, dict) else {}
