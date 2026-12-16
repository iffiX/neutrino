"""Making the state's ``ai_tools`` section true, account by account.

The section says whether the machine's AI tools use the hub's gateway, with
its endpoint and the device's key, and names the accounts it acts on, each
with its own models for each tool. While it is on, each named account is switched with the
desktop client's steps, run as that account; an account this agent switched
that the section no longer names, and every one of them when the section is
off, is switched back with the client's deactivation. An account whose
records already carry the wanted settings is not run again, and a state the
agent applied once is not applied again, so a failed account is tried again
only with a state of another hash.

cc-switch is the copy the agent fetched from the hub into ``bin`` under the
records' directory. Before any account is run, a copy of the version the
section names is made sure of; one that cannot be had fails every account
and leaves the state to be applied again. Holding an account's lock, no
switch is made once the machine has no binding.

The records live under the state root, one directory per account, root's
own. Each account's switch or switch back holds that account's lock from
start to end, so two agent processes never run cc-switch for one account at
once, and a run that waits too long for it is that account's
``switch_failed``. On Windows the account's login travels in the state only while the
section is on, so the login an account was switched with is kept beside its
records, root's own, until it is switched back.

Not pure: runs cc-switch as accounts and writes the records.
"""

# PEP 604 unions below are annotations only; this keeps them lazy so the
# agent still imports on the Python 3.9 that older Raspbian ships.
from __future__ import annotations

import contextlib
import functools
import json
import os
import shutil
import tarfile
import tempfile
import threading
import zipfile

from neutrino_agent.ai_tools.account_lock import AiToolsAccountLock
from neutrino_agent.ai_tools.account_session import AiToolsAccountSession
from neutrino_agent.ai_tools import switcher_copy
from neutrino_agent.ai_tools.constants import (
    AI_TOOLS_APPS,
    AI_TOOLS_CC_SWITCH_ARTIFACT_KEY,
    AI_TOOLS_CC_SWITCH_MODULE,
    AI_TOOLS_CODE_ACCOUNT_NO_PROFILE,
    AI_TOOLS_CODE_ACCOUNT_UNKNOWN,
    AI_TOOLS_CODE_CREDENTIAL_MISSING,
    AI_TOOLS_CODE_DOWNLOAD_FAILED,
    AI_TOOLS_CODE_NO_PLATFORM_BUILD,
    AI_TOOLS_CODE_SWITCH_FAILED,
    AI_TOOLS_DETAIL_LIMIT,
    AI_TOOLS_DIR_NAME,
    AI_TOOLS_LOCK_DIR_NAME,
    AI_TOOLS_LOGIN_NAME,
    AI_TOOLS_MODULE_SETTINGS,
    AI_TOOLS_RECORD_SUFFIX,
    AI_TOOLS_RESTARTED_MODULES,
    AI_TOOLS_STATE_FAILED,
    AI_TOOLS_STATE_SWITCHED,
    AI_TOOLS_STATE_SWITCHED_BACK,
)
from neutrino_agent.ai_tools.switcher import AiToolsAccountSwitcher
from neutrino_agent.constants import AGENT_STEP_ARTIFACT, AGENT_STEP_TOOLS
from neutrino_agent.exceptions import ModuleApplyError, ToolSwitchError
from neutrino_agent.modules.shared.base import ModuleStep
from neutrino_agent.modules.shared.package import check_received, remove_received
from neutrino_agent.streams.package import CODE_UNREACHABLE


def result(
    account: str, state: str, code: str = "", params: "dict | None" = None
) -> dict:
    """One account's line in the report."""
    return {
        "account": account,
        "state": state,
        "code": code,
        "params": dict(params or {}),
    }


class AiToolsApplier:
    """Switches the named accounts' AI tools to the hub and back."""

    def __init__(
        self,
        *,
        platform,
        log=print,
        root_dir: str = "",
        is_bound=None,
        module_settings=None,
        restart_instance=None,
    ):
        """
        Args:
            platform: The machine's platform, which runs as an account.
            log: Callable used for progress messages.
            root_dir: Where the records and the copy of cc-switch live;
                empty is ``ai_tools`` under the state root.
            is_bound: Says whether the machine still has a binding; a
                switch is made only while it does. None makes every switch.
            module_settings: Called with a module and an account once a
                switch back put back the file of the module's tool;
                writes the module's settings into the account's files
                again while the module is installed for the account, and
                returns what it wrote, one line each. None writes nothing.
            restart_instance: Called with a module and an account once a
                switch or a switch back changed the record of the module's
                tool; restarts the account's instance of the module while it
                runs, and returns what it did, one line each. None restarts
                nothing.
        """
        self._platform = platform
        self._log = log
        self._root = root_dir or os.path.join(
            platform.agent_var_dir(), AI_TOOLS_DIR_NAME
        )
        self._binary = switcher_copy.binary_path(self._root, platform.os_name)
        self._is_bound = is_bound
        self._module_settings = module_settings
        self._restart_instance = restart_instance
        self._lock = threading.Lock()
        self._applied_hash: "str | None" = None
        self._results: "list | None" = None

    def apply(self, section, state_hash: str, receive=None) -> None:
        """Make one state's section true, once per state, in the caller's thread.

        Args:
            section: The state's ``ai_tools``; anything but a dict leaves
                every account as it is.
            state_hash: The state's hash; a hash applied before is not
                applied again, and one whose copy of cc-switch could not be
                had is not marked applied.
            receive: Called with the module and the artifact; opens
                ``package {module, artifact, digest}`` to the hub and returns
                ``{"path", "sha256"}`` or ``{"code", "params"}``; None
                fetches nothing.
        """
        with self._lock:
            if state_hash and state_hash == self._applied_hash:
                return
        for step in self.steps(section, receive=receive):
            try:
                step.run(None)
            except ModuleApplyError:
                return
        if isinstance(section, dict):
            with self._lock:
                self._applied_hash = state_hash

    def steps(self, section, receive=None) -> list:
        """The steps that make one state's section true.

        ``artifact cc_switch`` comes first while no copy of the version the
        section names is there, then one ``tools {account}`` per account
        the section names, then one per account it switched that the
        section no longer names. Each step puts its account's result in the
        report as it ends; until then the account keeps its last result,
        which after the agent's start is switched for an account whose
        records stand now.

        Args:
            section: The state's ``ai_tools``; anything but a dict plans
                nothing.
            receive: Called with the module and the artifact, as
                :meth:`apply` takes it.

        Returns:
            :class:`ModuleStep` each; none for a section that names no
            account and leaves none, whose results are then empty.
        """
        if not isinstance(section, dict):
            return []
        is_enabled = bool(section.get("is_enabled"))
        named = []
        if is_enabled:
            for entry in section.get("accounts") or []:
                if isinstance(entry, dict) and str(entry.get("account", "") or ""):
                    named.append(entry)
        names = [str(entry["account"]) for entry in named]
        switched = self.switched_accounts()
        leaving = [name for name in switched if name not in names]
        results: dict = {}
        with self._lock:
            if not names and not leaving:
                self._results = []
                return []
            if self._results is None:
                self._results = [
                    result(account, AI_TOOLS_STATE_SWITCHED) for account in switched
                ]
        version = str(section.get("cc_switch_version", "") or "")
        if not is_enabled and os.path.isfile(self._binary):
            version = ""
        artifact = section.get(AI_TOOLS_CC_SWITCH_ARTIFACT_KEY)
        steps = []
        if not self._is_copy_current(version):
            steps.append(
                ModuleStep(
                    name=AGENT_STEP_ARTIFACT,
                    params={"name": AI_TOOLS_CC_SWITCH_MODULE},
                    run=functools.partial(
                        self._run_copy,
                        version,
                        dict(artifact) if isinstance(artifact, dict) else {},
                        receive,
                        names + leaving,
                    ),
                )
            )
        for entry in named:
            configs = entry.get("tool_configs")
            steps.append(
                ModuleStep(
                    name=AGENT_STEP_TOOLS,
                    params={"account": str(entry["account"])},
                    run=functools.partial(
                        self._run_switch,
                        results,
                        names + leaving,
                        str(entry["account"]),
                        str(entry.get("password", "") or ""),
                        section,
                        configs if isinstance(configs, dict) else {},
                    ),
                )
            )
        for account in leaving:
            steps.append(
                ModuleStep(
                    name=AGENT_STEP_TOOLS,
                    params={"account": account},
                    run=functools.partial(
                        self._run_switch_back, results, names + leaving, account
                    ),
                )
            )
        return steps

    def switch_back_all(self) -> list:
        """Switch back every account this agent switched, before it goes.

        Returns:
            Each account's result.
        """
        accounts = self.switched_accounts()
        refusal = self._ensure_copy("", {}, None) if accounts else None
        if refusal is not None:
            results = self._refused_all(accounts, refusal)
        else:
            results = [self._switch_back(account) for account in accounts]
        with self._lock:
            self._results = results
        return results

    def remove_copy(self) -> list:
        """Delete the copy of cc-switch the agent fetched.

        Returns:
            What was removed, one path each.
        """
        return switcher_copy.remove_copy(self._root)

    def report(self) -> dict:
        """The report's ``ai_tools`` section.

        Returns:
            ``{accounts: [{account, state, code, params, has_records}]}``:
            the results of the last state applied, or, before a state
            arrived since the agent started, every account whose records
            stand, as switched; from a state's arrival each account whose
            records stood then, as switched, until its step ends;
            ``has_records`` read from the records at this moment.
        """
        with self._lock:
            held = self._results
        if held is None:
            held = [
                result(account, AI_TOOLS_STATE_SWITCHED)
                for account in self.switched_accounts()
            ]
        return {
            "accounts": [
                {**entry, "has_records": self._has_records(entry["account"])}
                for entry in held
            ]
        }

    def switched_accounts(self) -> list:
        """The accounts a tool's record is kept for, sorted."""
        try:
            names = os.listdir(self._root)
        except OSError:
            return []
        return sorted(
            name
            for name in names
            if not name.startswith(".") and self._has_records(name)
        )

    def _is_copy_current(self, version: str) -> bool:
        """Whether a copy of cc-switch of the version named is there. An empty version takes any copy."""
        if not os.path.isfile(self._binary):
            return False
        return not version or switcher_copy.installed_version(self._root) == version

    def _run_copy(
        self, version: str, artifact: dict, receive, accounts: list, context
    ) -> None:
        """The ``artifact cc_switch`` step: a copy of the version named, fetched when it is not there.

        Raises:
            ModuleApplyError: The copy's refusal, which is every account's
                result; the steps after it do not run.
        """
        refusal = self._ensure_copy(version, artifact, receive)
        if refusal is None:
            return
        with self._lock:
            self._results = self._refused_all(accounts, refusal)
        raise ModuleApplyError(refusal["code"], dict(refusal["params"]))

    def _run_switch(
        self,
        results: dict,
        accounts: list,
        account: str,
        password: str,
        section: dict,
        tool_configs: dict,
        context,
    ) -> None:
        """One ``tools {account}`` step that points an account's tools at the hub."""
        switched = self._switch(account, password, section, tool_configs)
        if switched is not None:
            results[account] = switched
        self._keep_results(results, accounts)

    def _run_switch_back(
        self, results: dict, accounts: list, account: str, context
    ) -> None:
        """One ``tools {account}`` step that puts an account's tools back."""
        results[account] = self._switch_back(account)
        self._keep_results(results, accounts)

    def _keep_results(self, results: dict, accounts: list) -> None:
        """The report's results in the plan's order: each account's done so far, the last one before for the rest."""
        with self._lock:
            held = {entry["account"]: entry for entry in self._results or []}
            self._results = [
                results.get(account) or held[account]
                for account in accounts
                if account in results or account in held
            ]

    def _switch(
        self, account: str, password: str, section: dict, tool_configs: dict
    ) -> "dict | None":
        """Point one account's tools at the hub, holding its lock, or say why not.

        Args:
            account: The account.
            password: Its login, on Windows alone.
            section: The state's ``ai_tools`` section.
            tool_configs: The account's own models for each tool.

        Returns:
            The account's result, None when the machine has no binding any
            more and nothing was done.
        """
        try:
            with self._account_lock(account):
                if self._is_bound is not None and not self._is_bound():
                    return None
                return self._switch_held(account, password, section, tool_configs)
        except ToolSwitchError as error:
            return self._refused(account, error)

    def _switch_held(
        self, account: str, password: str, section: dict, tool_configs: dict
    ) -> dict:
        """Point one account's tools at the hub with its own models, or say why not."""
        session = self._session(account, password)
        if isinstance(session, dict):
            return session
        switcher = AiToolsAccountSwitcher(
            session=session, record_dir=self._account_dir(account)
        )
        base_url = str(section.get("base_url", "") or "")
        api_key = str(section.get("api_key", "") or "")
        configs = tool_configs
        lengths = section.get("context_lengths")
        lengths = lengths if isinstance(lengths, dict) else {}
        if switcher.is_current(
            base_url=base_url,
            api_key=api_key,
            tool_configs=configs,
            context_lengths=lengths,
        ):
            return result(account, AI_TOOLS_STATE_SWITCHED)
        if password:
            self._write_login(account, password)
        held = self._module_settings_held(account)
        records = self._restarted_records(account)
        try:
            with self._platform.account_session(account, password=password):
                switched = switcher.activate(
                    base_url=base_url,
                    api_key=api_key,
                    tool_configs=configs,
                    context_lengths=lengths,
                )
        except ToolSwitchError as error:
            self._drop_unswitched(account)
            return self._refused(account, error)
        except Exception as error:  # noqa: BLE001 - reported, never raised
            self._drop_unswitched(account)
            return self._failed(account, error)
        finally:
            self._write_module_settings(account, held)
            self._restart_instances(account, records)
        self._log(
            f"ai_tools: {account} switched {', '.join(switched)}"
            if switched
            else f"ai_tools: {account} switched back the tools turned off"
        )
        return result(account, AI_TOOLS_STATE_SWITCHED)

    def _switch_back(self, account: str) -> dict:
        """Put one account's tools back, holding its lock, or say why not."""
        try:
            with self._account_lock(account):
                return self._switch_back_held(account)
        except ToolSwitchError as error:
            return self._refused(account, error)

    def _switch_back_held(self, account: str) -> dict:
        """Put one account's tools back, and forget its records once that took."""
        password = self._read_login(account)
        session = self._session(account, password)
        if isinstance(session, dict):
            return session
        switcher = AiToolsAccountSwitcher(
            session=session, record_dir=self._account_dir(account)
        )
        held = self._module_settings_held(account)
        records = self._restarted_records(account)
        try:
            with self._platform.account_session(account, password=password):
                notes = switcher.deactivate()
        except ToolSwitchError as error:
            return self._refused(account, error)
        except Exception as error:  # noqa: BLE001 - reported, never raised
            return self._failed(account, error)
        finally:
            self._write_module_settings(account, held)
            self._restart_instances(account, records)
        shutil.rmtree(self._account_dir(account), ignore_errors=True)
        self._log(f"ai_tools: {account} switched back: {', '.join(notes)}")
        return result(account, AI_TOOLS_STATE_SWITCHED_BACK)

    def _ensure_copy(self, version: str, artifact: dict, receive) -> "dict | None":
        """Have a copy of cc-switch of the version named, fetched when it is not there.

        Args:
            version: The version the section names; empty takes any copy.
            artifact: The section's ``cc_switch_artifact``, ``{name, kind,
                digest}``; empty when the hub has no build for the platform.
            receive: Opens a package stream to the hub; None fetches nothing.

        Returns:
            None when a copy is there, else ``{"code", "params"}``:
            ``hub_unreachable`` with no hub to ask, ``no_platform_build
            {module}`` when the section names no artifact, the hub's own
            refusal, ``package_digest_mismatch {artifact}`` for bytes that
            are not the artifact's, and ``download_failed {file, sources}``
            when the archive would not unpack.
        """
        is_there = os.path.isfile(self._binary)
        if is_there and (
            not version or switcher_copy.installed_version(self._root) == version
        ):
            return None
        if receive is None:
            return None if is_there else {"code": CODE_UNREACHABLE, "params": {}}
        name = str(artifact.get("name", "") or "")
        if not name or not str(artifact.get("digest", "") or ""):
            return {
                "code": AI_TOOLS_CODE_NO_PLATFORM_BUILD,
                "params": {"module": AI_TOOLS_CC_SWITCH_MODULE},
            }
        received = receive(AI_TOOLS_CC_SWITCH_MODULE, artifact)
        path = str(received.get("path", "") or "")
        if not path:
            return {
                "code": str(received.get("code", "") or CODE_UNREACHABLE),
                "params": dict(received.get("params") or {}),
            }
        try:
            refusal = check_received(artifact, received)
            if refusal is not None:
                return refusal
            switcher_copy.install_copy(
                path,
                root=self._root,
                os_name=self._platform.os_name,
                kind=str(artifact.get("kind", "") or ""),
                version=version,
                open_to_accounts=self._platform.open_to_accounts,
            )
        except (OSError, tarfile.TarError, zipfile.BadZipFile, ValueError) as error:
            self._log(f"ai_tools: {name} did not unpack: {str(error)[:200]}")
            return {
                "code": AI_TOOLS_CODE_DOWNLOAD_FAILED,
                "params": {"file": name, "sources": []},
            }
        finally:
            remove_received(path)
        named = f"cc-switch {version}" if version else "cc-switch"
        self._log(f"ai_tools: {named} fetched from the hub")
        return None

    def _refused_all(self, accounts: list, refusal: dict) -> list:
        """The same refusal as every account's result."""
        self._log(f"ai_tools: {refusal['code']} {refusal['params']}")
        return [
            result(
                account,
                AI_TOOLS_STATE_FAILED,
                refusal["code"],
                {"account": account, **refusal["params"]},
            )
            for account in accounts
        ]

    def _session(self, account: str, password: str):
        """The session that reaches one account, or its failure as a result."""
        try:
            home = self._platform.account_home(account)
        except KeyError:
            return self._no_home(account)
        except Exception as error:  # noqa: BLE001 - reported, never raised
            return self._failed(account, error)
        if self._platform.os_name == "windows" and not password:
            return result(
                account,
                AI_TOOLS_STATE_FAILED,
                AI_TOOLS_CODE_CREDENTIAL_MISSING,
                {"account": account},
            )
        return AiToolsAccountSession(
            platform=self._platform,
            account=account,
            home=home,
            binary=self._binary,
            password=password,
        )

    def _no_home(self, account: str) -> dict:
        """The result of an account with no home: no profile yet, or no account."""
        try:
            is_had = self._platform.has_account(account)
        except Exception as error:  # noqa: BLE001 - reported, never raised
            return self._failed(account, error)
        return result(
            account,
            AI_TOOLS_STATE_FAILED,
            (
                AI_TOOLS_CODE_ACCOUNT_NO_PROFILE
                if is_had
                else AI_TOOLS_CODE_ACCOUNT_UNKNOWN
            ),
            {"account": account},
        )

    def _account_lock(self, account: str) -> AiToolsAccountLock:
        """The lock one account's switch or switch back holds."""
        return AiToolsAccountLock(
            path=os.path.join(self._root, AI_TOOLS_LOCK_DIR_NAME, account),
            account=account,
        )

    def _refused(self, account: str, error: ToolSwitchError) -> dict:
        """A refusal as the account's result."""
        self._log(f"ai_tools: {account}: {error.code} {error.params}")
        return result(
            account,
            AI_TOOLS_STATE_FAILED,
            error.code,
            {"account": account, **error.params},
        )

    def _failed(self, account: str, error: Exception) -> dict:
        """An unexpected error as the account's ``switch_failed``."""
        self._log(f"ai_tools: {account}: {error}")
        return result(
            account,
            AI_TOOLS_STATE_FAILED,
            AI_TOOLS_CODE_SWITCH_FAILED,
            {"account": account, "detail": str(error)[:AI_TOOLS_DETAIL_LIMIT]},
        )

    def _has_records(self, account: str) -> bool:
        """Whether any tool of one account has a record."""
        return any(
            os.path.isfile(
                os.path.join(self._account_dir(account), app + AI_TOOLS_RECORD_SUFFIX)
            )
            for app in AI_TOOLS_APPS
        )

    def _module_settings_held(self, account: str) -> list:
        """The tools of :data:`AI_TOOLS_MODULE_SETTINGS` with a record for one account."""
        return [
            app
            for app in AI_TOOLS_MODULE_SETTINGS
            if os.path.isfile(
                os.path.join(self._account_dir(account), app + AI_TOOLS_RECORD_SUFFIX)
            )
        ]

    def _write_module_settings(self, account: str, held: list) -> None:
        """Have each module write its settings again into a tool's file put back since ``held``."""
        if self._module_settings is None:
            return
        for app in held:
            if app in self._module_settings_held(account):
                continue
            module = AI_TOOLS_MODULE_SETTINGS[app]
            try:
                notes = self._module_settings(module, account)
            except (OSError, ModuleApplyError) as error:
                self._log(
                    f"ai_tools: {account}: {module} settings not written: {error}"
                )
                continue
            for note in notes:
                self._log(f"{module}: {note}")

    def _restarted_records(self, account: str) -> dict:
        """The record of each tool of :data:`AI_TOOLS_RESTARTED_MODULES` for one account, None where there is none."""
        records = {}
        for app in AI_TOOLS_RESTARTED_MODULES:
            path = os.path.join(
                self._account_dir(account), app + AI_TOOLS_RECORD_SUFFIX
            )
            try:
                with open(path, encoding="utf-8") as handle:
                    records[app] = handle.read()
            except OSError:
                records[app] = None
        return records

    def _restart_instances(self, account: str, before: dict) -> None:
        """Have each module restart the account's instance where its tool's record changed since ``before``."""
        if self._restart_instance is None:
            return
        after = self._restarted_records(account)
        for app, module in AI_TOOLS_RESTARTED_MODULES.items():
            if after.get(app) == before.get(app):
                continue
            try:
                notes = self._restart_instance(module, account)
            except (OSError, ModuleApplyError) as error:
                self._log(f"ai_tools: {account}: {module} not restarted: {error}")
                continue
            for note in notes:
                self._log(f"{module}: {note}")

    def _drop_unswitched(self, account: str) -> None:
        """Remove an account's directory when no tool of it has a record."""
        if not self._has_records(account):
            shutil.rmtree(self._account_dir(account), ignore_errors=True)

    def _account_dir(self, account: str) -> str:
        return os.path.join(self._root, account)

    def _read_login(self, account: str) -> str:
        """The login an account was switched with; empty when none is kept."""
        try:
            with open(
                os.path.join(self._account_dir(account), AI_TOOLS_LOGIN_NAME),
                "r",
                encoding="utf-8",
            ) as stream:
                held = json.load(stream)
        except (OSError, ValueError):
            return ""
        return str(held.get("password", "") or "") if isinstance(held, dict) else ""

    def _write_login(self, account: str, password: str) -> None:
        """Keep the login an account is switched with, root's own."""
        directory = self._account_dir(account)
        os.makedirs(directory, mode=0o700, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=directory, prefix=".login_")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                json.dump({"password": password}, stream)
            os.chmod(temporary, 0o600)
            os.replace(temporary, os.path.join(directory, AI_TOOLS_LOGIN_NAME))
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(temporary)
            raise
