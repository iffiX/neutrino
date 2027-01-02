"""Every exception kind the hub declares, in one table.

A kind is here only because a caller acts on it: a coded refusal the panel
answers with, a locked vault the API reports with its own status, a device
with no live channel. Everything else raises one of Python's own, and a
command that exited non-zero raises ``subprocess.CalledProcessError``.
"""


class KeyMaterialError(ValueError):
    """Raised when pasted key material cannot be used.

    Attributes:
        code: Machine name of the refusal; the panel does the wording.
        params: The values the refusal's sentence needs.
    """

    def __init__(self, code: str, params: dict | None = None):
        super().__init__(code)
        self.code = code
        self.params = params or {}


class PasswordRefusedError(ValueError):
    """Raised when a password does not satisfy its rule set.

    Attributes:
        code: Machine name of the refusal; the askers do the wording.
        params: The values the refusal's sentence needs.
    """

    def __init__(self, code: str, params: dict | None = None):
        super().__init__(code)
        self.code = code
        self.params = params or {}


class ServiceFieldInvalidError(ValueError):
    """Raised when a declared service carries a field that cannot be stored.

    Attributes:
        code: Machine name of the refusal; the pages do the wording.
        params: The values the refusal's sentence needs.
    """

    def __init__(self, code: str, params: dict | None = None):
        super().__init__(code)
        self.code = code
        self.params = params or {}


class AccountTestRefusedError(ValueError):
    """Raised when an account fails the test before it is written.

    Attributes:
        code: ``account_unknown``, ``account_no_login``,
            ``credential_invalid`` or ``account_logon_refused``; the askers
            do the wording.
        params: The values the refusal's sentence needs.
    """

    def __init__(self, code: str, params: dict | None = None):
        super().__init__(code)
        self.code = code
        self.params = params or {}


class VaultLockedError(ValueError):
    """Raised when the vault's data key state file is missing.

    Attributes:
        code: The machine name callers answer with.
    """

    code = "vault_locked"

    def __init__(self):
        super().__init__("the vault is locked: no data key on this box")


class VaultPassphraseError(ValueError):
    """Raised when a passphrase does not open what it was offered."""


class AgentOfflineError(ConnectionError):
    """Raised when a device has no live channel.

    Attributes:
        code: The machine name callers answer with.
        params: The device the channel was wanted for.
    """

    code = "agent_offline"

    def __init__(self, device: str):
        super().__init__(device)
        self.params = {"device": device}


class StreamRefusedError(ConnectionError):
    """Raised when an agent will not open a stream, or never answers.

    Attributes:
        code: The typed reason, for every surface to word.
        params: What the wording names.
    """

    def __init__(self, code: str, params: "dict | None" = None):
        super().__init__(code)
        self.code = code
        self.params = dict(params or {})


class DownloadFailedError(ConnectionError):
    """Raised when no source of a download serves it.

    Attributes:
        code: ``download_failed``, which every surface words.
        params: ``{file, sources}``, each source ``{source, reason,
            detail}``.
    """

    code = "download_failed"

    def __init__(self, file: str, sources: list):
        super().__init__(f"no source served {file}")
        self.params = {"file": file, "sources": [dict(item) for item in sources]}


class DownloadTooLargeError(ValueError):
    """Raised when a download is larger than its caller takes.

    Attributes:
        limit: The largest size taken, in bytes.
    """

    def __init__(self, limit: int):
        super().__init__(f"the download is larger than {limit} bytes")
        self.limit = limit


class DownloadStoppedError(RuntimeError):
    """Raised when a download ends because its caller stopped it."""


class AgentArtifactFetchError(RuntimeError):
    """Raised when an agent package or module artifact cannot be produced.

    Attributes:
        code: The typed reason, for every surface to word.
        params: What the wording names.
    """

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params


class HubUpdateError(RuntimeError):
    """Raised when the hub's own update cannot be staged or handed over.

    Attributes:
        code: The typed reason, one of the ``HUB_UPDATE_REASON_*`` words,
            which the state file records and the panel words.
        params: What the wording names.
    """

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params


class AiAccountRefusedError(RuntimeError):
    """Raised when the AI gateway will not carry out an account action.

    Attributes:
        code: What the panel words, one of ``gateway_unreachable``,
            ``login_expired``, ``unsupported_kind``, ``unknown_account``,
            ``account_level_mismatch``, ``management_key_missing``,
            ``quota_read_unsupported``, ``quota_read_failed`` or
            ``quota_read_unparsed``.
        params: What the wording needs, by name.
    """

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params


class AiTestRefusedError(RuntimeError):
    """Raised when a test of an AI source cannot start, or a request of it fails.

    Attributes:
        code: What the panel words: ``ai_test_running``,
            ``ai_test_request_failed`` or ``ai_test_timed_out``.
        params: What the wording needs, by name.
    """

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params


class FrpVendorError(RuntimeError):
    """Raised when a frp vendor refuses, or does not answer as one.

    Attributes:
        code: ``frp_credential_refused``, ``frp_not_signed_in``,
            ``frp_vendor_unreachable``, ``frp_config_unusable`` or
            ``frp_tunnel_unknown``; the panel does the wording.
        params: What the wording names, ``title`` always among them.
    """

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params


class DdnsProviderError(ConnectionError):
    """Raised when a DNS host refuses DDNS, or does not answer as one.

    Attributes:
        code: ``ddns_credential_refused``, ``ddns_provider_unreachable``,
            ``ddns_record_refused`` or ``ddns_update_throttled``; the panel
            does the wording.
        detail: The provider's own words, or the hub's for a record it will
            not write.
    """

    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


class CloudflareApiError(RuntimeError):
    """Raised when Cloudflare refuses a call, or does not answer as itself.

    Attributes:
        code: ``cloudflare_token_refused``, ``cloudflare_api_failed`` or
            ``cloudflare_unreachable``; the panel does the wording.
        params: What the wording names: ``detail``, Cloudflare's own words.
    """

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params


class TailscaleApiError(ConnectionError):
    """Raised when Tailscale's API refuses the OAuth client, or does not answer.

    Attributes:
        code: ``tailscale_oauth_refused``, ``tailscale_tag_refused`` or
            ``tailscale_unreachable``; the panel does the wording.
        detail: Tailscale's own words, or the reason the call failed.
    """

    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


class NetworkApplyError(RuntimeError):
    """Raised when a network apply ran every step and some of them failed.

    Attributes:
        failures: One ``{code, params}`` per failed step; the panel does the
            wording.
    """

    def __init__(self, message: str, failures: list[dict]):
        super().__init__(message)
        self.failures = failures


class TaskExitStatusError(RuntimeError):
    """Raised by a task's source to end the task with a status of its own.

    Attributes:
        exit_status: The status the task finishes with.
    """

    def __init__(self, exit_status: int):
        super().__init__(f"exit status {exit_status}")
        self.exit_status = exit_status


class WizardAborted(RuntimeError):
    """Raised when the wizard cannot go on.

    A refused answer, an answers document it cannot use, or nothing to read
    from.
    """
